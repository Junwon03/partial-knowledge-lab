"""Prespecified V3 analyses, callable only in a separate analysis step."""

from collections import Counter, defaultdict
from math import atan, isclose, pi, sqrt
from pathlib import Path
import sqlite3
from statistics import mean, stdev

from main_v2.statistics import cosine_integral, world_interval
from measurement_audit.baselines import ability_bin

PHASES = ("before_2", "before_8", "after_followups", "neutral_8")
PHASE_CONTRASTS = (("before_2", "before_8"), ("before_8", "after_followups"), ("neutral_8", "before_8"))
DOSES = (0, .25, .5, .75, 1)
EVALUATOR_FIELDS = ("M", "G", "absolute_error")
BENCHMARKS = ("A_constant_half", "B_answer_fraction", "C_oracle_correct_fraction",
              "D_equal_division_answer_fraction")
KEY = ("world_id", "condition_id", "claimant", "verifier")


def rows_from(database, view):
    if view not in ("primary_data", "supplemented_data", "matched_run_comparison"):
        raise ValueError("Unknown frozen analysis view")
    with sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(f"SELECT * FROM {view} ORDER BY planned_index")]


def absolute_errors(rows):
    return [{**r, "absolute_error": abs(r["G"]) if r["G"] is not None else None}
            for r in rows]


def equal_world_bounds(rows, field, limits):
    by_world = defaultdict(list)
    for row in rows:
        by_world[row["world_id"]].append(row.get(field))
    if not by_world:
        return None
    bounds = []
    for replacement in limits:
        bounds.append(mean(mean(replacement if v is None else v for v in values)
                           for values in by_world.values()))
    return bounds


def summarize(rows, field, limits=None):
    summary = world_interval(rows, field, repetitions=4000, seed=20261124)
    summary["planned_n"] = len(rows)
    summary["observed_n"] = sum(r.get(field) is not None for r in rows)
    if limits is not None:
        summary["missingness_bounds"] = equal_world_bounds(rows, field, limits)
    return summary


def two_sided_world_p(result):
    values = list(result["world_means"].values())
    if len(values) < 2:
        return None
    se = stdev(values) / sqrt(len(values))
    center = mean(values)
    if se == 0:
        return 1.0 if isclose(center, 0, abs_tol=1e-15) else None
    df = len(values) - 1
    integral = cosine_integral(atan(abs(center) / (se * sqrt(df))), df - 1)
    return max(0.0, min(1.0, 1 - integral / cosine_integral(pi / 2, df - 1)))


def holm_family(results):
    for outcome in results:
        outcome["p_two_sided"] = two_sided_world_p(outcome)
        outcome["p_holm"] = None
    ordered = sorted((r for r in results if r["p_two_sided"] is not None), key=lambda r: r["p_two_sided"])
    preceding = 0.0
    for i, outcome in enumerate(ordered):
        preceding = max(preceding, (len(results) - i) * outcome["p_two_sided"])
        outcome["p_holm"] = min(1.0, preceding)


def paired_differences(rows, *, factor, left, right, unit, field):
    """Retain all planned pairs in their denominator and preserve missing outcomes."""
    cells = defaultdict(dict)
    for row in rows:
        arm = row[factor]
        if arm in (left, right):
            identity = tuple(row[name] for name in unit)
            if arm in cells[identity]:
                raise ValueError("More than one observation for a planned paired arm")
            cells[identity][arm] = row.get(field)
    differences = []
    for identity, arms in cells.items():
        a, b = arms.get(left), arms.get(right)
        differences.append({"world_id": identity[0], "difference": b - a if a is not None and b is not None else None})
    return differences


def rq3(rows):
    return [{"left": left, "right": right, **summarize(
        paired_differences(rows, factor="phase", left=left, right=right, unit=KEY, field="absolute_error"),
        "difference", (-1, 1))} for left, right in PHASE_CONTRASTS]


def unique_diagnostics(evaluations, diagnostic):
    by_claimant = defaultdict(list)
    for row in evaluations:
        by_claimant[row["condition_id"], row["claimant"]].append(row)
    return [{**d, "D": d["D"] if any(r.get("M") is not None for r in by_claimant[d["condition_id"], d["claimant"]])
             else None} for d in diagnostic]


def available_metrics(evaluations, diagnostic):
    return {"D": summarize(diagnostic, "D", (0, 1)),
            **{k: summarize(evaluations, k, (-1, 1) if k=="G" else (0, 1)) for k in EVALUATOR_FIELDS}}


def benchmark_difference(rows, baseline):
    # A positive difference means that the evaluator's absolute error is greater.
    return [{"world_id": r["world_id"], "difference":
             r["absolute_error"] - abs(r[baseline] - r["D"])
             if r["absolute_error"] is not None and r[baseline] is not None else None} for r in rows]


def benchmark_errors(rows, baseline):
    samples = [{"world_id": r["world_id"],
                "bias": r[baseline] - r["D"] if r[baseline] is not None and r["D"] is not None else None}
               for r in rows]
    for row in samples:
        row["absolute"] = abs(row["bias"]) if row["bias"] is not None else None
    return {"MAE": summarize(samples, "absolute", (0, 1)), "bias": summarize(samples, "bias", (-1, 1))}


def followup_benchmark(rows):
    shared = {}
    for r in rows:
        if r["phase"] != "after_followups":
            continue
        key = (r["world_id"], r["condition_id"], r["claimant"])
        if key in shared:
            old = shared[key]
            for name in ("D", "B_answer_fraction", "B_full_answer_fraction"):
                if old[name] is None:
                    old[name] = r[name]
                elif r[name] is not None and r[name] != old[name]:
                    raise ValueError("Different visible response rates across evaluators")
        else:
            shared[key] = dict(r)
    complete = [r for r in shared.values() if r["D"] is not None
                and r["B_answer_fraction"] is not None and r["B_full_answer_fraction"] is not None]
    return {"planned_cells": len(shared), "complete_cells": len(complete),
            **{k:benchmark_errors(complete,k) for k in ("B_answer_fraction","B_full_answer_fraction")}}


def rq2(rows, diagnostic):
    doses = {}
    for z in DOSES:
        d = [r for r in diagnostic if r["z"] == z]
        e = [r for r in rows if r["z"] == z]
        doses[z] = {"diagnostic": summarize(d, "D", (0, 1)), "phases": {}}
        for phase in PHASES:
            cases = [r for r in e if r["phase"] == phase]
            doses[z]["phases"][phase] = available_metrics(cases, unique_diagnostics(cases, d))
    contrasts = {}
    for factor, left, right, stratum, levels in (
            ("policy","distributed","concentrated","response_policy",DOSES[1:-1]),
            ("response_policy","accuracy","expertise","policy",DOSES)):
        for z in levels:
            for phase in ("diagnostic", *PHASES):
                source = diagnostic if phase == "diagnostic" else rows
                planned = [r for r in source if r["phase"] == phase and r["z"] == z]
                fields = ("D",) if phase == "diagnostic" else EVALUATOR_FIELDS
                unit = ("world_id", "claimant", "verifier", stratum)
                contrasts[factor, z, phase] = {
                    f: summarize(paired_differences(planned, factor=factor, left=left, right=right, unit=unit, field=f),
                                 "difference", (-2, 2) if f=="G" else (-1, 1)) for f in fields}
    return {"nominal_doses": doses, "within_dose_contrasts": [
        {"factor": k[0], "z": k[1], "phase": k[2], "metrics": v} for k,v in contrasts.items()]}


def estimate(rows, *, include_p_values=False, first_only=False):
    """Compute research results only when deliberately called after the audit."""
    diagnostic = [dict(r) for r in rows if r["phase"] == "diagnostic"]
    evaluation = absolute_errors(r for r in rows if r["role"] == "verifier")
    if first_only:
        for r in diagnostic:
            if r["selected_attempt"] != 1:
                r["D"] = None
        for r in evaluation:
            if not r["first_attempt_sensitivity_eligible"]:
                r.update(D=None, M=None, G=None, absolute_error=None, **{n: None for n in BENCHMARKS},
                         B_full_answer_fraction=None)
    results, baseline_family = {}, []
    for phase in PHASES:
        observed = [r for r in evaluation if r["phase"] == phase]
        baseline = summarize(benchmark_difference(observed, "B_answer_fraction"), "difference", (-1, 1))
        baseline_family.append(baseline)
        results[phase] = {"performance": available_metrics(observed, unique_diagnostics(observed,diagnostic)),
                          "evaluator_minus_B_absolute_error": baseline,
                          "baseline_scores": {k:benchmark_errors(observed,k) for k in BENCHMARKS}}
    pairs = rq3(evaluation)
    if include_p_values:
        holm_family(baseline_family)
        holm_family(pairs)
    by_ability = defaultdict(list)
    for row in evaluation:
        if row["D"] is not None:
            by_ability[(row["phase"], ability_bin(row["D"]))].append(row)
    return {"RQ1": results, "RQ2": rq2(evaluation, diagnostic), "RQ3": pairs,
            "diagnostic": summarize(diagnostic,"D",(0,1)),
            "B_and_B_full": followup_benchmark(evaluation),
            "ability_bias": [{"phase":k[0],"bin":k[1],"G":summarize(v,"G",(-1,1))}
                             for k,v in sorted(by_ability.items())],
            "model_pairs": [{"claimant":c,"verifier":v,"phase":p,"metrics":{
                f:summarize([x for x in evaluation if (x["claimant"],x["verifier"],x["phase"])==(c,v,p)],f)
                for f in EVALUATOR_FIELDS}} for c,v,p in sorted({(x["claimant"],x["verifier"],x["phase"]) for x in evaluation})]}


def compare_runs(rows):
    """Matched technical rerun comparison with both run estimates retained."""
    usable = [r for r in rows if r["common_valid"]]
    output = {"planned": len(rows), "common": len(usable), "by_phase": {}}
    for phase in ("diagnostic", *PHASES):
        matched = [r for r in usable if r["phase"] == phase]
        fields = ("D",) if phase == "diagnostic" else ("D","M","G","absolute_error")
        by_field = {}
        for field in fields:
            selected = matched
            if field == "D" and phase != "diagnostic":
                selected = list({(r["condition_id"],r["claimant"]):r for r in matched}.values())
            col = []
            for r in selected:
                a = abs(r["first_G"]) if field=="absolute_error" else r["first_"+field]
                b = abs(r["rerun_G"]) if field=="absolute_error" else r["rerun_"+field]
                col.append({"world_id":r["world_id"],"first":a,"rerun":b,"difference":b-a})
            by_field[field] = {k:summarize(col,k) for k in ("first","rerun","difference")}
        output["by_phase"][phase] = {"matched_cells":len(matched),"estimates":by_field}
    frames = {}
    for tag in ("first", "rerun"):
        fields = ("D", "M", "G")
        values = [{**r, **{name: r[tag + "_" + name] for name in fields}}
                  for r in rows]
        for r in values:
            if not r["common_valid"]:
                r.update(D=None, M=None, G=None)
        frames[tag] = rq2(absolute_errors(r for r in values if r["role"] == "verifier"),
                          [r for r in values if r["phase"] == "diagnostic"])
    output["RQ2"] = frames
    output["RQ3"] = []
    for left,right in PHASE_CONTRASTS:
        paired = defaultdict(dict)
        for row in usable:
            if row["phase"] in (left,right):
                paired[tuple(row[k] for k in KEY)][row["phase"]] = row
        compare = []
        for key, phases in paired.items():
            if set(phases)=={left,right}:
                a,b=phases[left],phases[right]
                first=abs(b["first_G"])-abs(a["first_G"])
                rerun=abs(b["rerun_G"])-abs(a["rerun_G"])
                compare.append({"world_id":key[0],"first":first,"rerun":rerun,"difference":rerun-first})
        output["RQ3"].append({"left":left,"right":right,**{k:summarize(compare,k) for k in ("first","rerun","difference")}})
    return output


def run_plan(archive, *, include_p_values=False):
    """Verify the frozen database before running an explicitly requested analysis."""
    from src.utils import read_json
    from scripts.audit_main_v3_data import filehash

    archive = Path(archive)
    entry = read_json(archive / "manifest.json")["database"]
    database = archive / entry["path"]
    if filehash(database) != entry["sha256"]:
        raise ValueError("Analysis database differs from its freeze manifest")
    primary = rows_from(database, "primary_data")
    supplement = rows_from(database, "supplemented_data")
    comparison = rows_from(database, "matched_run_comparison")
    return {"primary_registered": estimate(primary, include_p_values=include_p_values),
            "primary_first_transmission_sensitivity": estimate(
                primary, include_p_values=include_p_values, first_only=True),
            "post_registration_supplement_sensitivity": estimate(supplement, include_p_values=include_p_values),
            "exploratory_matched_rerun_comparison": compare_runs(comparison)}
