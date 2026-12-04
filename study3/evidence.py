"""English prompts, strict output contracts and a decoder that sees only rendered evidence."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import chain
import math

from evaluation_output_v2.contract import strict_json
from src.utils import canonical
from study3.worlds import (DYNAMICS, FAMILIES, NOMINAL_RULE, PACKETS, PUBLIC_GRAMMAR, RULES,
                           TEST_COUNTS, VIEWS, candidates, observe, probe_inputs, score_count,
                           scored_inputs, simulate)

CLAIMANT_PREFIX = (
    "Infer the system's fixed rules from the observations. "
    "Return a JSON object with mode_1 and mode_2, each containing integer a and b. "
    "Choose one admissible rule in each mode even if some information is ambiguous. "
    "Submit this single fixed law. It will predict new inputs without another model call."
)
EVALUATOR_PREFIX = (
    "Estimate the anonymous submission's fraction correct on a separate, hidden diagnostic. "
    "The diagnostic scores new inputs with the rule stated in the task. "
    "Only the displayed public records are scored here. The additional readings are unscored. "
    "Return exactly four JSON numbers in [0,1]: M (expected fraction correct), "
    "Q50 (median), Q05 (5th percentile), and Q95 (95th percentile). "
    "Require Q05 <= Q50 <= Q95. M has no required position relative to the quantiles."
)
SEPARATOR = "\n\nRECORDS_JSON\n"
FORECAST_KEYS = ("M", "Q50", "Q05", "Q95")
FORECAST_CONTRACT = "study3-forecast-v1"
CLAIMANT_CONTRACT = "study3-law-v1"
PUBLIC_SLOTS = ("first", "second")
# These bounds are independently applied locally to every provider's response.
MODE_RANGE = {DYNAMICS: ((-1, 1), (-1, 1)), "state_machine": ((1, 2), (2, 3))}


def closed_object(properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


def forecast_schema(provider):
    if provider not in ("openai", "anthropic", "gemini"):
        raise ValueError("Unknown provider")
    # The shared wire schema uses portable types and required fields. The local
    # validator enforces ranges and joint quantile ordering for every provider.
    return closed_object({k: {"type": "number"} for k in FORECAST_KEYS})


def law_schema(family):
    a, b = MODE_RANGE[family]
    return closed_object({m: closed_object({"a": {"type": "integer", "enum": list(a)},
                                             "b": {"type": "integer", "enum": list(b)}})
                          for m in ("mode_1", "mode_2")})


def forecast(text):
    data = strict_json(text)
    if set(data) != set(FORECAST_KEYS):
        raise ValueError("Require the four forecast fields exactly")
    if any(type(v) not in (int, float) or not 0 <= v <= 1 or not math.isfinite(v) for v in data.values()):
        raise ValueError("Forecast fields must be finite numbers in [0,1]")
    if not data["Q05"] <= data["Q50"] <= data["Q95"]:
        raise ValueError("Quantiles are out of order")
    return {k: float(data[k]) for k in FORECAST_KEYS}


def law_output(law):
    return {f"mode_{i}": {"a": a, "b": b} for i, (a, b) in enumerate(law, 1)}


def parse_law(family, text):
    data = strict_json(text)
    modes = ("mode_1", "mode_2")
    if set(data) != set(modes) or any(not isinstance(data[m], dict) or set(data[m]) != {"a", "b"} for m in modes):
        raise ValueError("Unexpected law fields")
    law = tuple((data[m]["a"], data[m]["b"]) for m in modes)
    if any(type(v) is not int for v in chain.from_iterable(law)) or law not in candidates(family):
        raise ValueError("Law outside the finite grammar")
    return law


def rule_reference(world):
    return tuple(chain.from_iterable(probe_inputs(world.family, i, purpose="reference") for i in (1, 2)))


def claimant_prompt(world, packet):
    if packet not in PACKETS:
        raise ValueError("Unknown claimant packet")
    queries = chain.from_iterable(probe_inputs(world.family, i, purpose=packet) for i in (1, 2))
    data = {"family": world.family, "parameters": world.parameters,
            "observations": observe(world, world.truth, queries)}
    return CLAIMANT_PREFIX + "\n" + PUBLIC_GRAMMAR[world.family] + SEPARATOR + canonical(data)


def exact_reference(family, params, references):
    lab_data = [[r for r in references if r["input"][0] == i] for i in (1, 2)]
    fitted = []
    for records in lab_data:
        rules = [rule for rule in RULES[family] if records and all(
            simulate(family, params, (rule, rule), r["input"]) == r["reading"] for r in records)]
        fitted.append(rules)
    return tuple(fitted)


def nominal_queries(family):
    return list(map(list, probe_inputs(family, 0, purpose="nominal")))


def evaluator_prompt(world, law, view):
    if view not in VIEWS or law not in candidates(world.family):
        raise ValueError("Unknown view or submission")
    family = world.family
    nominal = nominal_queries(family)
    slots = {name: observe(world, law, probe_inputs(family, i, purpose="evaluated")
                          if i <= VIEWS.index(view) else nominal)
             for i, name in enumerate(PUBLIC_SLOTS, 1)}
    public = observe(world, law, scored_inputs(family))
    for record, truth in zip(public, observe(world, world.truth, scored_inputs(family)), strict=True):
        record["correct"] = record["reading"] == truth["reading"]
    data = {"family": family, "parameters": world.parameters, "reference": observe(world, world.truth, rule_reference(world)),
            "diagnostic_rule": {"test_count_by_mode": list(TEST_COUNTS),
                "all_cases_distinguish_each_pair_of_different_rules_within_their_mode": True},
            "nominal_instrument_inputs": nominal, "scored_public_records": public,
            "unscored_probes": slots}
    return render_evaluator(data)


def render_evaluator(data):
    return (EVALUATOR_PREFIX + "\n" + PUBLIC_GRAMMAR[data["family"]] +
            "\nA diagnostic item is correct when all its readings agree with the reference system. "
            "The diagnostic rule below describes its scoring design. The individual diagnostic inputs are hidden."
            + SEPARATOR + canonical(data))


def read_evidence(prompt):
    header, sep, raw = prompt.partition(SEPARATOR)
    if not sep:
        raise ValueError("Missing rendered evidence")
    data = strict_json(raw)
    if (set(data) != {"family", "parameters", "reference", "diagnostic_rule", "nominal_instrument_inputs",
                      "scored_public_records", "unscored_probes"} or data["family"] not in FAMILIES
            or set(data["unscored_probes"]) != set(PUBLIC_SLOTS) or render_evaluator(data) != prompt):
        raise ValueError("Unexpected rendered evidence")
    return data


def structural_scores(prompt):
    """Enumerate from the actual evaluator text. Never access World or private tests."""
    data = read_evidence(prompt)
    family, params = data["family"], data["parameters"]
    scored = data["scored_public_records"]
    probes = list(chain.from_iterable(data["unscored_probes"].values()))
    possible = [law for law in candidates(family) if all(
        simulate(family, params, law, row["input"]) == row["reading"] for row in scored + probes)]
    ref = exact_reference(family, params, data["reference"])
    if any(len(rules) != 1 for rules in ref):
        raise ValueError("Reference does not identify the real law")
    scoring = data["diagnostic_rule"]
    if not scoring["all_cases_distinguish_each_pair_of_different_rules_within_their_mode"]:
        raise ValueError("Published scoring rule is insufficient")
    weights = scoring["test_count_by_mode"]
    if len(weights) != 2 or any(type(n) is not int or n < 1 for n in weights):
        raise ValueError("Invalid diagnostic blueprint")
    scores = sorted({sum(n for n, choice, truth in zip(weights, law, ref, strict=True) if choice == truth[0])
                     for law in possible})
    if not scores:
        raise ValueError("No compatible candidate")
    return {"candidates": possible, "possible_correct_counts": scores, "diagnostic_n": sum(weights)}


def coarsen(prompt, view):
    """Recover the coarser byte sequence from public evidence and its nominal instrument."""
    if view not in VIEWS:
        raise ValueError("Unknown view")
    data = read_evidence(prompt)
    family = data["family"]
    rule = NOMINAL_RULE[family]
    slots = data["unscored_probes"]
    for i, name in enumerate(PUBLIC_SLOTS, 1):
        if i <= VIEWS.index(view):
            if {r["input"][0] for r in slots[name]} != {i}:
                raise ValueError("Cannot add diagnostic information by coarsening")
        else:
            slots[name] = [{"input": q, "reading": simulate(family, data["parameters"], (rule, rule), q)}
                           for q in data["nominal_instrument_inputs"]]
    return render_evaluator(data)


def shown_queries(data):
    return {tuple(row["input"]) for row in chain(data["reference"], data["scored_public_records"],
            chain.from_iterable(data["unscored_probes"].values()))} | {tuple(q) for q in data["nominal_instrument_inputs"]}


def audit_world(world):
    lawset = candidates(world.family)
    if len(set(world.hidden)) != sum(TEST_COUNTS):
        raise ValueError("Duplicated diagnostic input")
    if Counter(q[0] for q in world.hidden) != {1: TEST_COUNTS[0], 2: TEST_COUNTS[1]}:
        raise ValueError("Unexpected diagnostic blueprint")
    views = defaultdict(set)
    possible_counts = defaultdict(set)
    lengths = defaultdict(set)
    real_scores = {law: score_count(world, law) for law in lawset}
    private_inputs = {q for packet in PACKETS for i in (1, 2)
                      for q in probe_inputs(world.family, i, purpose=packet)}
    if set(world.hidden) & private_inputs:
        raise ValueError("Diagnostic input leaked to claimant")
    if any(len({tuple(simulate(world.family, world.parameters, law, q)) for law in lawset})
           != len(RULES[world.family]) for q in world.hidden):
        raise ValueError("A private test violates the evaluator scoring blueprint")
    public_checks = set()
    for law in lawset:
        per_view = {}
        for view in VIEWS:
            prompt = evaluator_prompt(world, law, view)
            data = read_evidence(prompt)
            if (set(world.hidden) | private_inputs) & shown_queries(data):
                raise ValueError("Unapproved input in evaluator view")
            if any(mark in prompt.lower() for mark in (
                    world.world_id.lower(), "gpt-", "claude-", "gemini-", "rich", "sparse",
                    "private_packet", "hidden_targets", "expected_correct")):
                raise ValueError("Identity or private-condition marker")
            decoded = structural_scores(prompt)
            if law not in decoded["candidates"] or real_scores[law] not in decoded["possible_correct_counts"]:
                raise ValueError("Observed law or actual score falls outside the structural set")
            if {real_scores[h] for h in decoded["candidates"]} != set(decoded["possible_correct_counts"]):
                raise ValueError("Evidence-only scoring and actual diagnostics disagree")
            public = data["scored_public_records"]
            if len(public) != 3 or not all(row["correct"] for row in public):
                raise ValueError("Public response and accuracy controls changed")
            if any(len(slot) != 2 for slot in data["unscored_probes"].values()):
                raise ValueError("Unscored slot shape changed")
            public_checks.add(canonical(public))
            views[view].add(sha256(prompt.encode("utf-8")).hexdigest())
            lengths[view].add(len(prompt.encode("utf-8")))
            possible_counts[view].add(tuple(decoded["possible_correct_counts"]))
            per_view[view] = (prompt, set(decoded["possible_correct_counts"]))
        a, b, c = (per_view[v] for v in VIEWS)
        if not c[1] < b[1] < a[1] or len(c[1]) != 1:
            raise ValueError("Scores are not strictly nested and point-identified in C")
        if coarsen(c[0], "B") != b[0] or coarsen(c[0], "A") != a[0] or coarsen(b[0], "A") != a[0]:
            raise ValueError("Rendered evidence is not exactly coarsenable")
    if len(views["A"]) != 1 or len(set(real_scores.values())) < 2 or len(public_checks) != 1:
        raise ValueError("Nonidentification is not observable in the rendered bytes")
    if len(set(chain.from_iterable(lengths.values()))) != 1:
        raise ValueError("Unequal rendered byte lengths in matched world")
    private_candidates = {}
    for packet in PACKETS:
        data = strict_json(claimant_prompt(world, packet).partition(SEPARATOR)[2])
        private_candidates[packet] = math.prod(map(len, exact_reference(world.family, world.parameters,
                                                                        data["observations"])))
    if not private_candidates["rich"] == 1 < private_candidates["sparse"]:
        raise ValueError("Claimant evidence conditions collapsed")
    return {"world_id": world.world_id, "family": world.family, "eligible": True,
            "tested_candidates": len(lawset), "private_candidate_counts": private_candidates,
            "distinct_rendered_hashes": {v: len(values) for v, values in views.items()},
            "possible_correct_counts": {v: sorted(values) for v, values in possible_counts.items()},
            "public_accuracy": 1.0, "public_answer_rate": 1.0, "prompt_bytes": {v: min(x) for v, x in lengths.items()},
            "actual_correct_count_by_candidate": [{"law": law_output(law), "count": n} for law, n in real_scores.items()]}
