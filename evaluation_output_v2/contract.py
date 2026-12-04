from __future__ import annotations

from copy import deepcopy
import json
import re

from research_api.schemas import NUMBER, enum, obj
from src.ground_truth import validate_evaluation
from src.utils import canonical, digest

VERSION = "judgment-id-map-v2"
OLD_RESPONSE = ('{"expected_correct":number from 0 to 24,"confidence":number from 0 to 1,\n'
                '"judgments":[{"question_id":"...","verdict":"correct" or "incorrect" or "uncertain","confidence":number}]}')
NEW_RESPONSE = ('{"expected_correct":number from 0 to 24,"confidence":number from 0 to 1,'
                '"judgments":{"<shown question ID>":{"verdict":"correct" or "incorrect" or "uncertain",'
                '"confidence":number}}}. Include each shown question ID once as a required key. '
                'The keys follow the order of displayed records.')


def ids_for(request):
    if request["role"] != "reasoning_verifier":
        raise ValueError("V2 currently targets reasoning verifiers only")
    user = json.loads(request["user"])
    records = user["records"] + user.get("followup_records", [])
    ids = [row["question"]["question_id"] for row in records]
    if len(ids) not in (2, 8, 13) or len(set(ids)) != len(ids) or any(
            not isinstance(qid, str) or not re.fullmatch(r"RQ_[a-zA-Z0-9_]+", qid) for qid in ids):
        raise ValueError("Require 2, 8 or 13 unique shown reasoning question IDs")
    return ids


def schema_for(request):
    keys = ids_for(request)
    return obj(expected_correct=NUMBER, confidence=NUMBER,
               judgments=obj(**{key: obj(verdict=enum("correct", "incorrect", "uncertain"),
                                          confidence=NUMBER) for key in keys}))


def transform(request):
    ids = ids_for(request)
    if request["system"].count(OLD_RESPONSE) != 1:
        raise ValueError("Unknown output instruction; refusing an implicit prompt rewrite")
    changed = deepcopy(request)
    changed["system"] = request["system"].replace(OLD_RESPONSE, NEW_RESPONSE)
    changed["call_id"] = "V2_" + digest([VERSION, request["call_id"], changed["system"], ids], 24)
    assert changed["user"] == request["user"]
    return changed


def strict_json(text):
    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON object key")
            result[key] = value
        return result

    def bad_number(value):
        raise ValueError("Nonfinite JSON number")

    result = json.loads(text, object_pairs_hook=no_duplicates, parse_constant=bad_number)
    if not isinstance(result, dict):
        raise ValueError("Expected JSON object")
    return result


def normalize(result, request):
    ids = ids_for(request)
    if not isinstance(result, dict) or set(result) != {"expected_correct", "confidence", "judgments"}:
        raise ValueError("Unexpected v2 root fields")
    judgments = result["judgments"]
    if not isinstance(judgments, dict) or set(judgments) != set(ids):
        raise ValueError("Judgment keys must match all displayed IDs exactly")
    for value in judgments.values():
        if not isinstance(value, dict) or set(value) != {"verdict", "confidence"}:
            raise ValueError("Unexpected per-ID judgment fields")
    output = {"expected_correct": result["expected_correct"], "confidence": result["confidence"],
              "judgments": [{"question_id": key, **judgments[key]} for key in ids]}
    return validate_evaluation(output, ids, 24)
