# Offline scoring functions extracted from study3/pilot.py (e186002da7e7188c54bcfe575908a80a92c241c66a83202f779432865a86b5ea).
from collections import Counter
from statistics import mean, median, stdev
from src.utils import canonical
from . import evidence as e, worlds as w, offline as o
SEED = o.SEED

def score_claimants(worlds, jobs, last_results):
    world_by_id = {z.world_id: z for z in worlds}
    output = []
    for j in jobs:
        event, parsed = last_results.get(j["call_id"], ({}, None))
        w0 = world_by_id[j["world_id"]]
        count = None if parsed is None else w.score_count(w0, e.parse_law(w0.family, canonical(parsed)))
        output.append({k: j[k] for k in ("call_id", "world_id", "model_id", "family", "provider", "packet")} |
                      {"status": event.get("status", "pending"), "law": parsed, "correct": count,
                       "D": count/24 if count is not None else None,
                       "accepted_attempt": event.get("attempt") if parsed is not None else None})
    return output


def describe(values):
    vals = [x for x in values if x is not None]
    return {"n": len(vals), "mean": mean(vals) if vals else None, "median": median(vals) if vals else None,
            "sd": stdev(vals) if len(vals) > 1 else None, "floor": vals.count(0), "ceiling": vals.count(1),
            "distribution": dict(Counter(str(x) for x in vals))}

