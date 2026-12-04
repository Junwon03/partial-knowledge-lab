from __future__ import annotations

from . import VERSION
from src.utils import digest, rng

BASE_PREDICATES = ("resource", "permit", "link_active", "blocked")
STAGES = ("eligible", "route", "ready", "authorized")
PREDICATES = BASE_PREDICATES + STAGES + ("external_review",)


def atom(org: str, predicate: str) -> str:
    return org + "::" + predicate


def generate_world(seed: int, index: int) -> dict:
    """48 base facts + 16 shared rule cards = 64 disclosure units.

    Three organizations per domain permit distinct public/diagnostic targets.
    Values and AND/OR rules are drawn once; no rejection sampling by outcomes.
    """
    r = rng(seed, VERSION, index)
    domains, organizations, cards = [], [], []
    wid = "RW_" + digest([seed, index, VERSION], 16)
    for i in range(4):
        domain = "division_" + str(i)
        domains.append(domain)
        orgs = ["org_" + f"{r.getrandbits(64):016x}" for _ in range(3)]
        for j, org in enumerate(orgs):
            organizations.append({"org": org, "domain": domain, "partner": orgs[(j + 1) % 3]})
            for predicate in BASE_PREDICATES:
                cards.append({"card_id": "RC_" + f"{r.getrandbits(96):024x}", "kind": "fact", "domain": domain,
                              "atom": atom(org, predicate), "value": bool(r.getrandbits(1))})
        for stage in STAGES:
            operation = "unless" if stage == "authorized" else r.choice(["all", "any"])
            cards.append({"card_id": "RC_" + f"{r.getrandbits(96):024x}", "kind": "rule", "domain": domain,
                          "stage": stage, "operation": operation, "iff": True,
                          "description": rule_description(stage, operation)})
    r.shuffle(cards)
    result = {"world_id": wid, "generator_version": VERSION, "seed": seed, "index": index,
              "domains": domains, "organizations": organizations, "cards": cards,
              "card_counts": {"facts": 48, "rules": 16, "total": 64},
              "semantics": "Open world. Explicit Boolean facts. Each disclosed rule is an iff definition. Missing is not false.",
              "unmodeled_predicate": "external_review"}
    validate_world(result)
    return result


def rule_description(stage: str, operation: str) -> str:
    inputs = {"eligible": "own resource and own permit", "route": "own eligible and own link_active",
              "ready": "own route and partner eligible", "authorized": "own ready and NOT own blocked"}[stage]
    logic = "all inputs" if operation == "all" else "any input" if operation == "any" else "ready is true AND blocked is explicitly false; blocked overrides ready"
    return f"For every organization in this division, {stage} is true IFF {logic}. Inputs: {inputs}."


def public_schema(world: dict) -> dict:
    # The roster and vocabulary are always-public structural information, not Z.
    return {"domains": list(world["domains"]), "organizations": world["organizations"],
            "predicates": list(PREDICATES), "semantics": world["semantics"]}


def validate_world(world: dict) -> None:
    if world["generator_version"] != VERSION or len(world["domains"]) != 4:
        raise ValueError("Wrong reasoning world version/domains")
    cards = world["cards"]
    if len(cards) != 64 or len({c["card_id"] for c in cards}) != 64:
        raise ValueError("Exactly 64 distinct disclosure cards required")
    roster = {o["org"]: o for o in world["organizations"]}
    if len(roster) != 12:
        raise ValueError("Exactly twelve organizations required")
    for domain in world["domains"]:
        orgs = [o for o in roster.values() if o["domain"] == domain]
        if len(orgs) != 3 or any(o["partner"] not in roster or roster[o["partner"]]["domain"] != domain for o in orgs):
            raise ValueError("Partner relations must stay in the division")
        facts = [c for c in cards if c["domain"] == domain and c["kind"] == "fact"]
        rules = [c for c in cards if c["domain"] == domain and c["kind"] == "rule"]
        expected = {atom(o["org"], p) for o in orgs for p in BASE_PREDICATES}
        if len(facts) != 12 or {f["atom"] for f in facts} != expected or any(type(f["value"]) is not bool for f in facts):
            raise ValueError("Duplicate, missing or contradictory base facts")
        if len(rules) != 4 or {c["stage"] for c in rules} != set(STAGES):
            raise ValueError("Every stage needs exactly one rule template")
        for rule in rules:
            allowed = {"unless"} if rule["stage"] == "authorized" else {"all", "any"}
            if rule["operation"] not in allowed or rule.get("iff") is not True:
                raise ValueError("Invalid Boolean rule/exception")
            if rule["description"] != rule_description(rule["stage"], rule["operation"]):
                raise ValueError("Rule description must match formal semantics")
