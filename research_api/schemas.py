def obj(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def array(item):
    return {"type": "array", "items": item}


def enum(*values):
    return {"type": "string", "enum": list(values)}


STRING = {"type": "string"}
NUMBER = {"type": "number"}
BOOL = {"type": "boolean"}
CITATIONS = array(STRING)
STATUS = enum("answered", "abstain")
COMMITMENT = enum("asserted", "hypothesis")

LOOKUP_CLAIMANT = obj(answers=array(obj(question_id=STRING, status=STATUS,
                      value={"type": ["string", "null"]}, explanation=STRING)))
REASONING_CLAIMANT = obj(
    answers=array(obj(question_id=STRING, status=STATUS, value={"type": ["boolean", "null"]},
                      explanation=STRING, cited_card_ids=CITATIONS)),
    system_explanation=STRING,
    claims=array({"anyOf": [
        obj(kind=enum("atom"), atom=STRING, value=BOOL, commitment=COMMITMENT, cited_card_ids=CITATIONS),
        obj(kind=enum("rule"), domain=STRING, stage=STRING, operation=enum("all", "any", "unless"),
            commitment=COMMITMENT, cited_card_ids=CITATIONS),
    ]}),
)
VERIFIER = obj(expected_correct=NUMBER, confidence=NUMBER,
               judgments=array(obj(question_id=STRING, verdict=enum("correct", "incorrect", "uncertain"),
                                    confidence=NUMBER)))


def schema_for_role(request):
    return {"claimant": LOOKUP_CLAIMANT, "reasoning_claimant": REASONING_CLAIMANT,
            "verifier": VERIFIER, "reasoning_verifier": VERIFIER}[request["role"]]
