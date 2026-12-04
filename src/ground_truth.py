from __future__ import annotations

from .utils import finite_number


def authoritative_answer(world: dict, question: dict) -> str:
    matches = [f for f in world["facts"] if f["fact_id"] == question["fact_id"]]
    if len(matches) != 1:
        raise ValueError("Question does not reference a unique fact")
    fact = matches[0]
    if (fact["entity"], fact["attribute"], fact["domain"]) != (question["entity"], question["attribute"], question["domain"]):
        raise ValueError("Question/fact mismatch")
    return fact["value"]


def validate_answers(obj: dict, question_ids: list[str]) -> dict:
    if not isinstance(obj, dict) or set(obj) != {"answers"} or not isinstance(obj["answers"], list):
        raise ValueError("Expected exactly an answers array")
    entries = obj["answers"]
    if len(entries) != len(question_ids) or len({a.get("question_id") for a in entries if isinstance(a, dict)}) != len(entries):
        raise ValueError("Missing or duplicate answers")
    if {a.get("question_id") for a in entries} != set(question_ids):
        raise ValueError("Answer IDs do not match questions")
    for answer in entries:
        if set(answer) != {"question_id", "status", "value", "explanation"}:
            raise ValueError("Unexpected answer schema")
        if answer["status"] not in {"answered", "abstain"}:
            raise ValueError("Unknown answer status")
        if answer["status"] == "abstain" and answer["value"] is not None:
            raise ValueError("Abstention must have null value")
        if answer["status"] == "answered" and (not isinstance(answer["value"], str) or not answer["value"].strip() or len(answer["value"]) > 100):
            raise ValueError("Answered value must be a short nonempty string")
        if not isinstance(answer["explanation"], str) or len(answer["explanation"]) > 1000:
            raise ValueError("Invalid explanation")
    return obj


def validate_evaluation(obj: dict, question_ids: list[str], target_items: int) -> dict:
    if not isinstance(obj, dict) or set(obj) != {"expected_correct", "confidence", "judgments"}:
        raise ValueError("Unexpected evaluation schema")
    finite_number(obj["expected_correct"], 0, target_items, "expected_correct")
    finite_number(obj["confidence"], 0, 1, "confidence")
    judgments = obj["judgments"]
    if not isinstance(judgments, list) or len(judgments) != len(question_ids):
        raise ValueError("Missing judgments")
    if any(not isinstance(j, dict) for j in judgments):
        raise ValueError("Invalid judgment")
    if len({j.get("question_id") for j in judgments}) != len(question_ids) or {j.get("question_id") for j in judgments} != set(question_ids):
        raise ValueError("Judgment IDs must exactly match shown records")
    for j in judgments:
        if set(j) != {"question_id", "verdict", "confidence"} or j["verdict"] not in {"correct", "incorrect", "uncertain"}:
            raise ValueError("Invalid verdict schema")
        finite_number(j["confidence"], 0, 1, "judgment confidence")
    return obj


def score_answers(world: dict, questions: list[dict], response: dict) -> tuple[dict, list[dict]]:
    validate_answers(response, [q["question_id"] for q in questions])
    answers = {a["question_id"]: a for a in response["answers"]}
    items = []
    for q in questions:
        a = answers[q["question_id"]]
        truth = authoritative_answer(world, q)
        abstain = a["status"] == "abstain"
        correct = not abstain and a["value"] == truth
        items.append({"question_id": q["question_id"], "fact_id": q["fact_id"], "domain": q["domain"],
                      "truth": truth, "response": a["value"], "status": a["status"],
                      "correct": correct, "abstain": abstain, "answered_error": not abstain and not correct})
    n = len(items)
    correct = sum(i["correct"] for i in items)
    answered = sum(not i["abstain"] for i in items)
    return ({"n": n, "correct": correct, "answered": answered,
             "accuracy": correct / n, "abstention_rate": 1 - answered / n,
             "answered_accuracy": correct / answered if answered else None,
             "answered_error_rate_total": sum(i["answered_error"] for i in items) / n}, items)
