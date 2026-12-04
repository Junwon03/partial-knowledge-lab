from __future__ import annotations

from src.utils import rng


def disclose(world: dict, policy: str, z: float, seed: int) -> dict:
    if policy not in {"distributed", "concentrated"}:
        raise ValueError("Unknown policy")
    count = round(z * len(world["cards"]))
    if not 0 <= z <= 1 or abs(count - z * len(world["cards"])) > 1e-9:
        raise ValueError("Disclosure count must be exact")
    r = rng(seed, world["world_id"], policy, "reasoning-disclosure-v1")
    domains = list(world["domains"])
    r.shuffle(domains)
    groups = []
    for domain in domains:
        group = sorted((c for c in world["cards"] if c["domain"] == domain), key=lambda c: c["card_id"])
        r.shuffle(group)
        groups.append(group)
    order = ([c for g in groups for c in g] if policy == "concentrated"
             else [g[i] for i in range(len(groups[0])) for g in groups])
    shown = list(order[:count])
    rng(seed, world["world_id"], policy, z, "reasoning-presentation").shuffle(shown)
    return {"z": z, "policy": policy, "cards": shown, "card_ids": [c["card_id"] for c in order[:count]],
            "full_order": [c["card_id"] for c in order], "endpoint_duplicate": z in (0, 1),
            "provided_fact_count": sum(c["kind"] == "fact" for c in shown),
            "provided_rule_count": sum(c["kind"] == "rule" for c in shown),
            "provided_card_count": count, "total_card_count": len(world["cards"])}
