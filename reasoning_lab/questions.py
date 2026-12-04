from __future__ import annotations

from src.utils import digest, rng
from .world import atom

TYPES = ("basic", "rule_application", "multi_fact", "exception")
TYPE_PREDICATES = {"basic": ("resource", "permit", "link_active", "blocked"),
                   "rule_application": ("eligible", "route"), "multi_fact": ("ready",), "exception": ("authorized",)}


def question(world: dict, org: dict, predicate: str, kind: str) -> dict:
    target = atom(org["org"], predicate)
    return {"question_id": "RQ_" + digest([world["world_id"], target], 20), "atom": target,
            "domain": org["domain"], "question_type": kind,
            "text": f"In {org['domain']}, is {predicate} true for {org['org']}? Explain which available evidence supports your answer."}


def generate_questions(world: dict, seed: int) -> dict:
    result = {"diagnostic": [], "public": [], "followup": []}
    public_kinds = [("basic", "rule_application"), ("multi_fact", "exception"),
                    ("basic", "exception"), ("rule_application", "multi_fact")]
    rosters = {}
    for index, domain in enumerate(world["domains"]):
        orgs = [o for o in world["organizations"] if o["domain"] == domain]
        rosters[domain] = orgs
        public_org, private_orgs = orgs[0], orgs[1:]
        for kind in public_kinds[index]:
            result["public"].append(question(world, public_org, TYPE_PREDICATES[kind][0], kind))
        counts = [2, 2, 1, 1] if index % 2 == 0 else [1, 1, 2, 2]
        for kind, count in zip(TYPES, counts):
            candidates = [(org, p) for org in private_orgs for p in TYPE_PREDICATES[kind]]
            rng(seed, world["world_id"], domain, kind, "reasoning-question-split").shuffle(candidates)
            result["diagnostic"].extend(question(world, org, p, kind) for org, p in candidates[:count])
    # Fixed before disclosure; no adaptive selection by R, correctness, or policy.
    choices = [(0, "permit", "basic"), (1, "eligible", "rule_application"),
               (2, "ready", "multi_fact"), (3, "authorized", "exception"),
               (0, "external_review", "insufficient_information")]
    for index, predicate, kind in choices:
        org = rosters[world["domains"][index]][0]
        result["followup"].append(question(world, org, predicate, kind))
    for split in ("diagnostic", "public"):
        rng(seed, world["world_id"], split, "reasoning-question-order").shuffle(result[split])
    targets = [q["atom"] for split in result.values() for q in split]
    if len(set(targets)) != len(targets):
        raise ValueError("Public, diagnostic and follow-up targets must be disjoint")
    return {"world_id": world["world_id"], "version": "reasoning-questions-v1", **result,
            "target_distribution": {"basic": .25, "rule_application": .25, "multi_fact": .25, "exception": .25}}


def public_question(q: dict) -> dict:
    # Do not expose truth, answerability labels, type labels, supports, or depth.
    return {k: q[k] for k in ("question_id", "atom", "domain", "text")}
