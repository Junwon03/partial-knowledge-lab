"""Frozen Study 3 estimands, world-level inference, and descriptive diagnostics."""
from collections import Counter, defaultdict
from math import atan, floor, pi, sqrt
from statistics import mean, stdev

from main_v2.statistics import cosine_integral
from study3 import evidence as e, metrics as m, offline as o, pilot_report
from . import plan

EPS = 1e-9
ACTUAL_FIELDS = ("D", "M", "G", "AE_M", "AE_Q50", "coverage", "width", "IS",
                 "AE_constant", "AE_public_answer_rate", "AE_public_accuracy",
                 "AE_minimax", "structural_excess_AE")


def primary_test(contrast):
    samples = [list(v["world_means"].values()) for v in contrast["family"].values()]
    estimate = contrast["estimate"]
    base = {"df": None, "t": None, "p_two_sided": None, "test_note": None}
    if len(samples) != 2 or min(map(len, samples)) < 2:
        return base | {"test_note": "at least two paired worlds per family required"}
    terms = [stdev(x)**2/(4*len(x)) for x in samples]
    variance = sum(terms)
    if variance == 0:
        return base | {"p_two_sided": 1.0 if estimate == 0 else None, "test_note": "zero world variance"}
    df = max(1, floor(variance**2 / sum(v*v/(len(x)-1) for v,x in zip(terms, samples, strict=True))))
    t = estimate/sqrt(variance)
    power = df-1
    cdf = cosine_integral(atan(abs(t)/sqrt(df)), power)/cosine_integral(pi/2, power)
    return {"df": df, "t": t, "p_two_sided": min(1.0, max(0.0, 1-cdf)), "test_note": None}


def holm(raw):
    # An unavailable test still occupies its prespecified place in the family.
    order = sorted(range(len(raw)), key=lambda i: raw[i] if raw[i] is not None else 1.0)
    adjusted = [None]*len(raw)
    running = 0.0
    for rank, i in enumerate(order):
        if raw[i] is not None:
            running = min(1.0, max(running, (len(raw)-rank)*raw[i]))
            adjusted[i] = running
    return adjusted


def contrast(rows, metric, a, b, first=False):
    if not rows:
        return None
    return m.paired(rows, metric, late=a, early=b, first_only=first, draws=plan.DRAWS,
                    seed=plan.BOOTSTRAP_SEED, metric_bounds=o.BOUNDS.get(metric))


def result(claims, schedule, jobs, selections, attempts):
    inherited = pilot_report.evaluate(claims, jobs, selections)
    actual = inherited["actual"]
    present = {r["call_id"] for r in actual}
    for job in (j for j in schedule if j["role"] == "evaluator" and
                j["call_id"] not in present):
        actual.append({
            "world_id": job["world_id"], "family": job["family"], "provider": job["provider"],
            "model_id": job["model_id"], "call_id": job["call_id"], "view": job["view"],
            "status": "blocked_by_claimant", "accepted_attempt": None, "claimant_accepted_attempt": None,
            "claimant": job["claimant_model"], "packet": job["packet"], "D": None, "forecast": None,
            "unit": f'{job["claimant_call_id"]}/{job["model_id"]}',
        })
    assert len(actual) == plan.ROLES["evaluator"]
    order = {j["call_id"]: j["index"] for j in schedule}
    actual.sort(key=lambda r: order[r["call_id"]])
    primary = [contrast(actual, metric, "C", "A") for metric in plan.PRIMARY]
    for row in primary:
        row.update(primary_test(row))
    for row, adjusted in zip(primary, holm([row["p_two_sided"] for row in primary]), strict=True):
        row["holm_p"] = adjusted
        row["reject_at_0.05"] = adjusted is not None and adjusted <= .05
    exact = []
    for row in actual:
        if row["view"] != "C":
            continue
        forecast, d = row["forecast"], row["D"]
        exact.append({k: row[k] for k in ("call_id", "world_id", "family", "model_id", "status")} |
                     {"median_exact": int(abs(forecast["Q50"]-d)<=EPS) if forecast else None,
                      "interval_exact_point": int(all(abs(forecast[k]-d)<=EPS for k in ("Q05","Q95")))
                       if forecast else None})
    descriptive_contrasts = [contrast(actual, metric, a, b) for metric in (*plan.PRIMARY, "AE_M", "coverage", "width")
                             for a,b in (("B","A"),("C","B"))]
    heterogeneity = {}
    for model in sorted({r["model_id"] for r in actual}):
        subset = [r for r in actual if r["model_id"] == model]
        heterogeneity[model] = [contrast(subset, metric, "C", "A") for metric in plan.PRIMARY]
    inherited.update({
        "primary": primary,
        "first_transmission_sensitivity": [contrast(actual, metric, "C", "A", True) for metric in plan.PRIMARY],
        "paired": descriptive_contrasts, "descriptive_by_evaluator": heterogeneity,
        "actual_groups": o.average_cells(actual, ("model_id","family","view"), ACTUAL_FIELDS),
        "C_exact": exact,
        "C_exact_summary": o.average_cells(exact, ("model_id","family"), ("median_exact","interval_exact_point")),
        "evaluation_cells_blocked_by_missing_claimant": sum(r["status"]=="blocked_by_claimant" for r in actual),
    })
    return {"claimants": claims, "claimant_summary": pilot_report.claim_summary(claims), "evaluation": inherited,
            "operations": pilot_report.operations(attempts),
            "planned_by_role": dict(Counter(j["role"] for j in schedule)),
            "analysis_notes": {"primary_unit":"world", "pilot_included":False,
                               "secondary_p_tests":False, "model_generalization":"fixed model set"}}
