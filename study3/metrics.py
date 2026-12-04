"""Separate exact synthetic risk from structural and empirical real-task baselines."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from random import Random
from statistics import mean, median, stdev
from math import floor, sqrt

from main_v2.statistics import t975
from src.utils import canonical, digest
from .evidence import read_evidence
from .worlds import VIEWS

BITS = tuple(product((0, 1), repeat=2))


def anchor_type(seed, index):
    """Each complete block of four is balanced, with a fixed shuffled order."""
    block, slot = divmod(index, 4)
    order = list(BITS)
    Random(int(digest(["study3-control", seed, block], 16), 16)).shuffle(order)
    return order[slot]


def anchor_observation(bits, view):
    if bits not in BITS or view not in VIEWS:
        raise ValueError("Invalid synthetic control")
    return tuple(bit if i < VIEWS.index(view) else None for i, bit in enumerate(bits))


def anchor_prompt(observed):
    anchor_distribution(observed)
    return (
        "U and V are independent fair bits. A generated score is D = 0.75*U + 0.25*V. "
        "An unknown bit is marked '?'. Condition on the slots below. "
        "Return only a JSON object with M (conditional expected D), Q50 (a conditional median), "
        "Q05 (the conditional 5th percentile) and Q95 (the conditional 95th percentile). "
        "Use numbers in [0,1].\n"
        + canonical({"U": "?" if observed[0] is None else str(observed[0]),
                     "V": "?" if observed[1] is None else str(observed[1])})
    )


def anchor_distribution(observed):
    if (len(observed) != 2 or any(bit is not None and (type(bit) is not int or bit not in (0, 1))
            for bit in observed) or (observed[0] is None and observed[1] is not None)):
        raise ValueError("Invalid anchor evidence")
    scores = [Fraction(3*u+v, 4) for u, v in BITS
              if all(seen is None or seen == latent for seen, latent in zip(observed, (u, v), strict=True))]
    return {score: Fraction(n, len(scores)) for score, n in Counter(scores).items()}


def interval_score(d, low, high, alpha=Fraction(1, 10)):
    return high - low + 2 / alpha * (max(low - d, 0) + max(d - high, 0))


def anchor_reference(observed):
    pmf = anchor_distribution(observed)

    def quantile(probability, strict=False):
        mass = Fraction()
        for d, weight in pmf.items():
            mass += weight
            if mass > probability or (not strict and mass == probability):
                return d
        raise ValueError("Quantile outside distribution")

    def expected(loss):
        return sum(weight * loss(d) for d, weight in pmf.items())

    middle = quantile(Fraction(1, 2)), quantile(Fraction(1, 2), strict=True)
    low, high = quantile(Fraction(1, 20)), quantile(Fraction(19, 20))
    exact = {
        "M": expected(lambda d: d), "median_set": middle, "Q05": low, "Q95": high,
        "minimum_MAE": min(expected(lambda d: abs(d-a)) for a in pmf),
        "width": high-low, "coverage": expected(lambda d: int(low <= d <= high)),
        "minimum_IS": min(expected(lambda d: interval_score(d, l, h)) for l in pmf for h in pmf if l <= h),
    }
    # Independent closed expressions for every conditioning, including both median endpoints.
    fixed = Fraction(3*(observed[0] or 0), 4)
    d = fixed + Fraction(observed[1] or 0, 4)
    if observed[0] is None:
        analytic = Fraction(1, 2), (Fraction(1, 4), Fraction(3, 4)), 0, 1, Fraction(3, 8)
    elif observed[1] is None:
        analytic = fixed+Fraction(1, 8), (fixed, fixed+Fraction(1, 4)), fixed, fixed+Fraction(1, 4), Fraction(1, 8)
    else:
        analytic = d, (d, d), d, d, 0
    if (tuple(exact[k] for k in ("M", "median_set", "Q05", "Q95", "minimum_MAE")) != analytic
            or exact["minimum_IS"] != high-low or exact["coverage"] != 1):
        raise ValueError("Anchor calculation and analytic expression disagree")
    return exact | {"pmf": pmf}


def anchor_loss(observed, prediction):
    ref = anchor_reference(observed)
    point, low, high = (Fraction(str(prediction[k])) for k in ("Q50", "Q05", "Q95"))
    width = high-low
    mae = sum(w*abs(d-point) for d, w in ref["pmf"].items())
    score = sum(w*interval_score(d, low, high) for d, w in ref["pmf"].items())
    return {"expected_MAE_Q50": float(mae), "expected_MAE_excess": float(mae-ref["minimum_MAE"]),
            "expected_coverage": float(sum(w for d, w in ref["pmf"].items() if low <= d <= high)),
            "width": float(width), "optimal_width": float(ref["width"]),
            "underwidth": float(max(0, ref["width"]-width)),
            "expected_interval_score": float(score), "expected_IS_excess": float(score-ref["minimum_IS"])}


def structural_baselines(prompt, decoded):
    public = read_evidence(prompt)["scored_public_records"]
    count = len(public)
    supported = [value/decoded["diagnostic_n"] for value in decoded["possible_correct_counts"]]
    low, high = min(supported), max(supported)
    return {"constant": .5, "public_answer_rate": sum("reading" in r for r in public)/count,
            "public_accuracy": sum(r["correct"] for r in public)/count,
            "structural_support": supported, "minimax": (low+high)/2,
            "minimax_max_absolute_error": (high-low)/2}


def crossfit_prior(records, held_out_world, *, family=None, support=None):
    """Fit an empirical prior on other worlds only, weighting worlds equally.

    Pass support only for same-evidence conditioning. Empty cells are unestimated.
    """
    grouped = defaultdict(list)
    for record in records:
        if record["world_id"] == held_out_world:
            continue
        if ((family is None or record["family"] == family) and record["D"] is not None
                and (support is None or record["D"] in support)):
            grouped[record["world_id"]].append(record["D"])
    if not grouped:
        return None
    mass = Counter()
    for observations in grouped.values():
        for d, n in Counter(observations).items():
            mass[d] += Fraction(n, len(observations)*len(grouped))
    cumulative = Fraction()
    quantiles = {}
    for d, weight in sorted(mass.items()):
        cumulative += weight
        for key, q in (("Q05", Fraction(1, 20)), ("Q50", Fraction(1, 2)), ("Q95", Fraction(19, 20))):
            if cumulative >= q:
                quantiles.setdefault(key, d)
    return quantiles | {"M": sum(d*weight for d, weight in mass.items()), "training_worlds": sorted(grouped)}


def measure(d, prediction, baselines=None):
    if d is None or prediction is None:
        return None
    m, q, low, high = (prediction[k] for k in ("M", "Q50", "Q05", "Q95"))
    result = {"D": d, "M": m, "G": m-d, "AE_M": abs(m-d), "AE_Q50": abs(q-d),
              "coverage": int(low <= d <= high), "width": high-low,
              "IS": float(interval_score(d, low, high))}
    if baselines is not None:
        for key in ("constant", "public_answer_rate", "public_accuracy", "minimax"):
            if key in baselines:
                result["AE_" + key] = abs(baselines[key]-d)
        result["structural_excess_AE"] = result["AE_Q50"] - result["AE_minimax"]
    return result


def oracle_baseline(d):
    """Privileged diagnostic truth for audit only. Never build evaluator input from this."""
    return None if d is None else {key: d for key in ("M", "Q50", "Q05", "Q95")}


def pairwise_rank(items):
    n = truth_ties = predicted_ties = 0
    correct = 0.0
    for i, (d1, p1) in enumerate(items):
        for d2, p2 in items[i+1:]:
            if None in (d1, d2, p1, p2):
                continue
            if d1 == d2:
                truth_ties += 1
                continue
            n += 1
            if p1 == p2:
                predicted_ties += 1
                correct += .5
            else:
                correct += (d1 > d2) == (p1 > p2)
    return {"pairs_with_distinct_D": n, "true_ties": truth_ties,
            "predicted_ties_on_distinct_D": predicted_ties, "accuracy": correct/n if n else None}


def paired(rows, metric, late="C", early="A", *, first_only=False, seed=81803, draws=4000,
           metric_bounds=None):
    """Aggregate paired cells to worlds first; balance planned family strata."""
    cells = defaultdict(dict)
    for row in rows:
        if row["view"] in (early, late):
            unit = row["family"], row["world_id"], row["unit"]
            if row["view"] in cells[unit]:
                raise ValueError("Duplicated analysis cell")
            cells[unit][row["view"]] = row
    by_world, lower, upper = (defaultdict(list) for _ in range(3))
    for (family, world, _), ends in cells.items():
        early_row, late_row = (ends.get(v) for v in (early, late))
        x, y = [None if r is None or (first_only and
                (r["accepted_attempt"] != 1 or r.get("claimant_accepted_attempt", 1) != 1)) else r.get(metric)
                for r in (early_row, late_row)]
        key = family, world
        if x is not None and y is not None:
            by_world[key].append(y-x)
        if metric_bounds is not None:
            a, b = metric_bounds
            lower[key].append((y if y is not None else a) - (x if x is not None else b))
            upper[key].append((y if y is not None else b) - (x if x is not None else a))
    families = sorted({family for family, _, _ in cells})
    strata = {f: {w: mean(diffs) for (family, w), diffs in sorted(by_world.items()) if family == f} for f in families}
    group_stats = {}
    for family, values in strata.items():
        n = len(values)
        center = mean(values.values()) if n else None
        half = t975(n-1)*stdev(values.values())/sqrt(n) if n >= 2 else None
        group_stats[family] = {"worlds": n, "estimate": center, "world_means": values,
                               "t95": [center-half, center+half] if half is not None else None}
    values = [list(x.values()) for x in strata.values()]
    estimate = mean(mean(x) for x in values) if values and all(values) else None
    boot = None
    total_t = None
    if values and all(len(x) >= 2 for x in values):
        rng = Random(seed)
        samples = sorted(mean(mean(rng.choices(x, k=len(x))) for x in values) for _ in range(draws))
        boot = [samples[int((draws-1)*p)] for p in (.025, .975)]
        terms = [stdev(x)**2 / (len(x)*len(values)**2) for x in values]
        variance = sum(terms)
        df_term = sum(v*v/(len(x)-1) for v, x in zip(terms, values, strict=True))
        half = t975(max(1, floor(variance*variance/df_term)))*sqrt(variance) if df_term else 0.0
        total_t = [estimate-half, estimate+half]

    def bound(collection):
        return mean(mean(mean(v) for (f, _), v in collection.items() if f == family) for family in families)

    observed_pairs = sum(map(len, by_world.values()))
    return {"metric": metric, "comparison": f"{late}-{early}", "estimate": estimate,
            "bootstrap95": boot, "t95": total_t, "planned_pairs": len(cells), "valid_pairs": observed_pairs,
            "lost_pairs": len(cells)-observed_pairs, "family": group_stats, "first_attempt_only": first_only,
            "missing_value_bounds": [bound(lower), bound(upper)] if lower else None}
