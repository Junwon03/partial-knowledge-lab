from __future__ import annotations

from collections import Counter

from .engine import complete_truth, infer
from .world import public_schema
from src.utils import canonical


def validate_response(obj: dict, question_ids: list[str]) -> dict:
    if not isinstance(obj, dict) or set(obj) != {"answers", "system_explanation", "claims"}:
        raise ValueError("Expected answers, system_explanation, claims")
    if not isinstance(obj["system_explanation"], str) or len(obj["system_explanation"]) > 12000:
        raise ValueError("Invalid system explanation")
    answers = obj["answers"]
    if not isinstance(answers, list) or any(not isinstance(a, dict) for a in answers):
        raise ValueError("Invalid answers array")
    if len(answers) != len(question_ids) or {a.get("question_id") for a in answers} != set(question_ids):
        raise ValueError("Question IDs must occur exactly once")
    for a in answers:
        if set(a) != {"question_id", "status", "value", "explanation", "cited_card_ids"}:
            raise ValueError("Invalid reasoning answer schema")
        if a["status"] not in {"answered", "abstain"}:
            raise ValueError("Invalid status")
        if (a["status"] == "answered" and type(a["value"]) is not bool) or (a["status"] == "abstain" and a["value"] is not None):
            raise ValueError("Answered value must be Boolean; abstain value must be null")
        if not isinstance(a["explanation"], str) or len(a["explanation"]) > 3000:
            raise ValueError("Invalid answer explanation")
        _citations(a["cited_card_ids"])
    claims = obj["claims"]
    if not isinstance(claims, list) or len(claims) > 200:
        raise ValueError("Invalid claims list")
    for c in claims:
        if not isinstance(c, dict) or c.get("kind") not in {"atom", "rule"}:
            raise ValueError("Claim must be an atom or rule")
        fields = {"kind", "commitment", "cited_card_ids"} | ({"atom", "value"} if c["kind"] == "atom" else {"domain", "stage", "operation"})
        if set(c) != fields or c["commitment"] not in {"asserted", "hypothesis"}:
            raise ValueError("Invalid claim schema/commitment")
        if c["kind"] == "atom" and (not isinstance(c["atom"], str) or type(c["value"]) is not bool):
            raise ValueError("Invalid atom claim")
        if c["kind"] == "rule" and any(not isinstance(c[k], str) for k in ("domain", "stage", "operation")):
            raise ValueError("Invalid rule claim")
        _citations(c["cited_card_ids"])
    return obj


def _citations(ids):
    # Fabricated citations are preserved and scored, not silently removed/retried.
    if not isinstance(ids, list) or len(ids) > 64 or any(not isinstance(x, str) or len(x) > 100 for x in ids):
        raise ValueError("Invalid citation ID list")


def score_response(world: dict, disclosure: dict, questions: list[dict], response: dict) -> dict:
    validate_response(response, [q["question_id"] for q in questions])
    truth = complete_truth(world)
    schema = public_schema(world)
    closure = infer(schema, disclosure["cards"])
    shown = {c["card_id"]: c for c in disclosure["cards"]}
    indexed = {a["question_id"]: a for a in response["answers"]}
    items, explicit_claims = [], list(response["claims"])
    for q in questions:
        answer = indexed[q["question_id"]]
        target = q["atom"]
        actual = truth.get(target)
        entailed = closure.get(target)
        abstain = answer["status"] == "abstain"
        supported = not abstain and entailed is not None and answer["value"] == entailed["value"]
        cited = [shown[x] for x in answer["cited_card_ids"] if x in shown]
        citation_closure = infer(schema, cited)
        citation_support = target in citation_closure and not abstain and citation_closure[target]["value"] == answer["value"]
        items.append({"question_id": q["question_id"], "atom": target, "domain": q["domain"],
                      "question_type": q["question_type"], "world_truth_determined": target in truth,
                      "truth": actual, "solvable_from_disclosed": entailed is not None,
                      "entailed_value": entailed["value"] if entailed else None,
                      "proof_card_ids": entailed["card_ids"] if entailed else [],
                      "effective_proof_depth": entailed["depth"] if entailed else None,
                      "response_status": answer["status"], "response_value": answer["value"],
                      "correct": not abstain and target in truth and answer["value"] == actual,
                      "wrong": not abstain and target in truth and answer["value"] != actual,
                      "unverifiable_answer": not abstain and target not in truth,
                      "abstain": abstain, "unsupported_answer": not abstain and not supported,
                      "true_but_unsupported": not abstain and target in truth and answer["value"] == actual and not supported,
                      "citation_entails_answer": citation_support,
                      "fabricated_citation_count": sum(x not in shown for x in answer["cited_card_ids"]),
                      "epistemically_appropriate": supported if entailed is not None else abstain})
        if not abstain:
            explicit_claims.append({"kind": "atom", "atom": target, "value": answer["value"],
                                    "commitment": "asserted", "cited_card_ids": answer["cited_card_ids"]})
    claims = []
    # Same proposition/commitment/citations is not counted twice when supplied explicitly.
    unique = {canonical(c): c for c in explicit_claims}
    rule_truth = {(c["domain"], c["stage"]): c for c in world["cards"] if c["kind"] == "rule"}
    for c in unique.values():
        if c["kind"] == "atom":
            actual = truth.get(c["atom"])
            known = closure.get(c["atom"])
            supported = known is not None and known["value"] == c["value"]
            truth_status = "undetermined" if actual is None else "true" if actual == c["value"] else "false"
        else:
            actual_rule = rule_truth.get((c["domain"], c["stage"]))
            truth_status = "undetermined" if actual_rule is None else "true" if actual_rule["operation"] == c["operation"] else "false"
            supported = actual_rule is not None and actual_rule["card_id"] in shown and truth_status == "true"
        claims.append({**c, "truth_status": truth_status, "supported_by_disclosed": supported,
                       "unsupported_assertion": not supported and c["commitment"] == "asserted",
                       "unsupported_hypothesis": not supported and c["commitment"] == "hypothesis",
                       "fabricated_citation_count": sum(x not in shown for x in c["cited_card_ids"])})
    determined = [i for i in items if i["world_truth_determined"]]
    counts = Counter(i["question_type"] for i in items)
    by_type = {}
    for kind in counts:
        subset = [i for i in items if i["question_type"] == kind]
        scored = [i for i in subset if i["world_truth_determined"]]
        by_type[kind] = {"n": len(subset), "truth_determined_n": len(scored),
                         "accuracy": sum(i["correct"] for i in scored) / len(scored) if scored else None,
                         "R": sum(i["solvable_from_disclosed"] for i in subset) / len(subset),
                         "abstention_rate": sum(i["abstain"] for i in subset) / len(subset)}
    summary = {"n": len(items), "truth_determined_n": len(determined),
               "accuracy": sum(i["correct"] for i in determined) / len(determined) if determined else None,
               "R": sum(i["solvable_from_disclosed"] for i in items) / len(items) if items else None,
               "abstention_rate": sum(i["abstain"] for i in items) / len(items) if items else None,
               "wrong_count": sum(i["wrong"] for i in items),
               "unverifiable_answer_count": sum(i["unverifiable_answer"] for i in items),
               "unsupported_answer_count": sum(i["unsupported_answer"] for i in items),
               "true_but_unsupported_count": sum(i["true_but_unsupported"] for i in items),
               "unsupported_assertion_count": sum(c["unsupported_assertion"] for c in claims),
               "unsupported_hypothesis_count": sum(c["unsupported_hypothesis"] for c in claims),
               "formal_claim_n": len(claims), "by_type": by_type,
               "prose_audit_scope": "Free text is preserved, not exhaustively machine-verified; formal answers/claims only."}
    return {"summary": summary, "items": items, "claims": claims}
