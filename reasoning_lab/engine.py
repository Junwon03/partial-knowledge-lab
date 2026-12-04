from __future__ import annotations

from fractions import Fraction
from itertools import combinations, product
from math import comb

from .world import BASE_PREDICATES, STAGES, atom, public_schema, validate_world


def ground_rules(schema: dict, cards: list[dict]) -> list[dict]:
    """Only the supplied rule cards are grounded; hidden definitions are never used."""
    rules = []
    for card in cards:
        if card["kind"] != "rule":
            continue
        for org in schema["organizations"]:
            if org["domain"] != card["domain"]:
                continue
            name, stage = org["org"], card["stage"]
            inputs = {
                "eligible": [(atom(name, "resource"), True), (atom(name, "permit"), True)],
                "route": [(atom(name, "eligible"), True), (atom(name, "link_active"), True)],
                "ready": [(atom(name, "route"), True), (atom(org["partner"], "eligible"), True)],
                "authorized": [(atom(name, "ready"), True), (atom(name, "blocked"), False)],
            }[stage]
            rules.append({"head": atom(name, stage), "operation": "all" if stage == "authorized" else card["operation"],
                          "inputs": inputs, "card_id": card["card_id"], "stage": stage})
    return rules


def infer(schema: dict, disclosed_cards: list[dict]) -> dict[str, dict]:
    """Three-valued, open-world inference with explicit false and short-circuit proofs.

    Each proof records actual premise cards and depth. Absence of a blocker does
    not establish NOT blocked. A known true blocker can establish not-authorized.
    """
    known = {}
    for card in disclosed_cards:
        if card["kind"] == "fact":
            if card["atom"] in known and known[card["atom"]]["value"] != card["value"]:
                raise ValueError("Contradictory disclosed facts")
            known[card["atom"]] = {"value": card["value"], "card_ids": [card["card_id"]], "depth": 0}
    rules = ground_rules(schema, disclosed_cards)
    for _ in range(len(rules) + 1):
        changed = False
        for rule in rules:
            if rule["head"] in known:
                continue
            literals = [(known.get(key), sign) for key, sign in rule["inputs"]]
            true = [entry for entry, sign in literals if entry is not None and entry["value"] == sign]
            false = [entry for entry, sign in literals if entry is not None and entry["value"] != sign]
            if rule["operation"] == "all" and false:
                value, premises = False, [min(false, key=lambda p: (len(p["card_ids"]), p["card_ids"]))]
            elif rule["operation"] == "any" and true:
                value, premises = True, [min(true, key=lambda p: (len(p["card_ids"]), p["card_ids"]))]
            elif len(true) == len(literals):
                value, premises = True, true
            elif len(false) == len(literals):
                value, premises = False, false
            else:
                continue
            support = {rule["card_id"]}.union(*(set(p["card_ids"]) for p in premises))
            known[rule["head"]] = {"value": value, "card_ids": sorted(support),
                                   "depth": 1 + max(p["depth"] for p in premises)}
            changed = True
        if not changed:
            return known
    raise ValueError("Inference did not reach a fixed point")


def complete_truth(world: dict) -> dict[str, bool]:
    """Independent total-world evaluator: direct stage-by-stage Boolean execution."""
    validate_world(world)
    truth = {c["atom"]: c["value"] for c in world["cards"] if c["kind"] == "fact"}
    rules = {(c["domain"], c["stage"]): c for c in world["cards"] if c["kind"] == "rule"}
    for stage in STAGES:
        for org in world["organizations"]:
            name = org["org"]
            if stage == "eligible":
                inputs = [truth[atom(name, "resource")], truth[atom(name, "permit")]]
            elif stage == "route":
                inputs = [truth[atom(name, "eligible")], truth[atom(name, "link_active")]]
            elif stage == "ready":
                inputs = [truth[atom(name, "route")], truth[atom(org["partner"], "eligible")]]
            else:
                truth[atom(name, stage)] = truth[atom(name, "ready")] and not truth[atom(name, "blocked")]
                continue
            truth[atom(name, stage)] = all(inputs) if rules[(org["domain"], stage)]["operation"] == "all" else any(inputs)
    return truth


def minimal_support_sets(world: dict, target: str) -> list[frozenset[str]]:
    """All minimal card sets proving the realized truth, for this acyclic language."""
    truth = complete_truth(world)
    if target not in truth:
        return []
    bases = {c["atom"]: c["card_id"] for c in world["cards"] if c["kind"] == "fact"}
    rules = {r["head"]: r for r in ground_rules(public_schema(world), world["cards"])}
    cache = {}

    def proofs(key):
        if key in cache:
            return cache[key]
        if key in bases:
            result = [frozenset([bases[key]])]
        else:
            rule = rules[key]
            literals = [(k, truth[k] == sign) for k, sign in rule["inputs"]]
            alternative = ((rule["operation"] == "all" and not truth[key]) or
                           (rule["operation"] == "any" and truth[key]))
            if alternative:
                decisive = [k for k, value in literals if value == truth[key]]
                candidates = [p | {rule["card_id"]} for k in decisive for p in proofs(k)]
            else:
                candidates = [frozenset().union(*parts, [rule["card_id"]])
                              for parts in product(*(proofs(k) for k, _ in literals))]
            unique = set(candidates)
            result = sorted((p for p in unique if not any(q < p for q in unique)), key=lambda p: (len(p), sorted(p)))
        cache[key] = result
        return result
    return proofs(target)


def uniform_subset_solvability(proofs: list[frozenset[str]], total: int, shown: int) -> Fraction:
    """Exact union probability for UNIFORM fixed-size card sampling, not our two policies."""
    if not 0 <= shown <= total:
        raise ValueError("Invalid subset size")
    if len(proofs) > 16:
        raise ValueError("Proof union too large for prototype inclusion-exclusion")
    result = Fraction(0)
    for size in range(1, len(proofs) + 1):
        for group in combinations(proofs, size):
            needed = len(frozenset().union(*group))
            chance = Fraction(comb(total - needed, shown - needed), comb(total, shown)) if needed <= shown else Fraction(0)
            result += chance if size % 2 else -chance
    return result
