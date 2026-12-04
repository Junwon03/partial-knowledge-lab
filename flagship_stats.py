# Analytical functions extracted verbatim from main_flagship/analysis.py (f0e30b11a4e4b382c4cb5b9461c897ba7bcc2975c6b72f1b5fb2f8ce14b9f795).
from collections import defaultdict
from types import SimpleNamespace
from scripts import main_v3_analysis as stats
plan = SimpleNamespace(PHASES=('before_2', 'before_8', 'after_followups'), PROVIDERS=('openai', 'anthropic', 'gemini'))
D_BANDS = ((0.25, "[0,.25]"), (0.50, "(.25,.50]"), (0.75, "(.50,.75]"), (1.0, "(.75,1]"))

def paired_summary(units, values, bounds):
    return stats.summarize([{"world_id": u["world_id"], "difference": v}
                            for u, v in zip(units, values)], "difference", bounds)


def calculate(rows, units, first=False):
    cells = {(r["unit_id"], r["provider"], r["phase"]): r for r in rows}
    def measure(unit, provider, phase, model):
        r = cells[unit["unit_id"], provider, phase]
        m = r[model + "_M"]
        return abs(m-r["D"]) if m is not None and (not first or r[model + "_first"]) else None

    def differences(provider, *parts):
        differences = []
        for u in units:
            values = []
            for model, phase, weight in parts:
                row = cells[u["unit_id"], provider, phase]
                val = abs(row["B"] - row["D"]) if model == "baseline" else measure(u, provider, phase, model)
                values.append(None if val is None else val * weight)
            differences.append(sum(values) if None not in values else None)
        return paired_summary(units, differences, (-1, 1) if len(parts) == 2 else (-2, 2))

    p2, p8, p13 = plan.PHASES
    e1 = [{"provider": p, "phase": phase, **differences(p, ("new", phase, 1), ("baseline", phase, -1))}
          for p in plan.PROVIDERS for phase in plan.PHASES]
    e2 = [{"provider": p, **differences(p, ("new", p13, 1), ("new", p8, -1))}
          for p in plan.PROVIDERS]
    e3_error = [{"provider": p, "phase": phase,
                 **differences(p, ("new", phase, 1), ("old", phase, -1))}
                for p in plan.PROVIDERS for phase in plan.PHASES]
    e3_change = [{"provider": p, **differences(p, ("new", p13, 1), ("new", p8, -1),
                                               ("old", p13, -1), ("old", p8, 1))}
                 for p in plan.PROVIDERS]
    secondary_volume = [{"provider": p, "model": m, **differences(p, (m, p8, 1), (m, p2, -1))}
                        for p in plan.PROVIDERS for m in ("new", "old")]
    secondary_benchmark = [{"provider": p, "from": a, "to": b,
                            **differences(p, ("new", b, 1), ("baseline", b, -1),
                                          ("new", a, -1), ("baseline", a, 1))}
                           for p in plan.PROVIDERS for a, b in ((p2, p8), (p8, p13))]
    families = {"E1_same_information": e1, "E2_new_followup": e2, "E3_dual_role_error": e3_error,
                "E3_direct_followup_difference": e3_change,
                "S1_public_observation_increase": secondary_volume,
                "S2_observation_by_benchmark_gap": secondary_benchmark}
    for family in families.values():
        stats.holm_family(family)
    return families


def descriptive(rows):
    result = []
    for factor in (None, "claimant", "z", "policy", "response_policy"):
        groups = defaultdict(list)
        for r in rows:
            groups[r["provider"], r["phase"], r[factor] if factor else "all"].append(r)
        for (provider, phase, level), data in sorted(groups.items(), key=lambda item: str(item[0])):
            def make(row):
                d, m, b = row["D"], row["new_M"], row["B"]
                return {"world_id": row["world_id"], "D": d, "R": row["R"], "M": m,
                        "G": m-d if m is not None else None, "MAE": abs(m-d) if m is not None else None,
                        "old_MAE": abs(row["old_M"]-d) if row["old_M"] is not None else None,
                        "benchmark_MAE": abs(b-d) if m is not None else None}
            measured = [make(r) for r in data]
            # Keep stratum-wise detailed inference exploratory and limit its size.
            fields = ("D", "R", "M", "G", "MAE", "old_MAE", "benchmark_MAE") if not factor else ("G", "MAE")
            result.append({"provider": provider, "phase": phase, "factor": factor, "level": level,
                           **{k: stats.summarize(measured, k) for k in fields}})
    return result


def diagnostic_bands(rows):
    groups = defaultdict(list)
    for row in rows:
        band = next(label for upper, label in D_BANDS if row["D"] <= upper)
        gap = row["new_M"] - row["D"] if row["new_M"] is not None else None
        if gap is not None and abs(gap) < 1e-12:
            gap = 0.0
        groups[row["new_model"], row["phase"], band].append({
            "world_id": row["world_id"], "D": row["D"] if gap is not None else None,
            "M": row["new_M"], "G": gap, "MAE": abs(gap) if gap is not None else None,
            "over": gap > 0 if gap is not None else None,
            "under": gap < 0 if gap is not None else None,
            "exact": gap == 0 if gap is not None else None,
        })
    return [{"model_id": model, "phase": phase, "D_band": label,
             **{k: stats.summarize(groups[model, phase, label], k)
                for k in ("D", "M", "G", "MAE", "over", "under", "exact")}}
            for model, phase in sorted({(r["new_model"], r["phase"]) for r in rows})
            for _, label in D_BANDS]

