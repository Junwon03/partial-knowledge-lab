"""Generate reproducible offline evidence and exercise the planned analysis with mocks."""

from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import mean

from src.utils import canonical, digest, write_json
from . import evidence as e, metrics as m, worlds as w

SEED = 29031129
PROFILES = ("optimal", "constant", "ignore_evidence", "overconfident", "too_wide", "malformed", "missing")
BOUNDS = {"AE_Q50": (0, 1), "IS": (0, 20), "width": (0, 1), "coverage": (0, 1)}


def generate(preset, seed, namespace):
    for family, n in zip(w.FAMILIES, w.PRESETS[preset], strict=True):
        for i in range(n):
            yield w.make_world(family, seed, namespace, i)


def mock_claimant(world, packet, model):
    prompt = e.claimant_prompt(world, packet)
    records = e.strict_json(prompt.partition(e.SEPARATOR)[2])["observations"]
    possible = list(product(*e.exact_reference(world.family, world.parameters, records)))
    # Seeds choose among the rules compatible with the observations, without looking at D.
    i = int(digest([prompt, model]), 16) % len(possible)
    return e.parse_law(world.family, canonical(e.law_output(possible[i])))


def mock_forecast(profile, low, high, *, optimal_mean=None, optimal_median=None):
    center = (low+high)/2 if optimal_mean is None else optimal_mean
    median = center if optimal_median is None else optimal_median
    rule = {
        "optimal": (center, median, low, high),
        "constant": (.5, .5, .4, .6),
        "ignore_evidence": (.5, .5, 0, 1),
        "overconfident": (center, median, median, median),
        "too_wide": (center, median, 0, 1),
        "malformed": (center, median, low, 2),
    }
    return None if profile == "missing" else canonical(dict(zip(e.FORECAST_KEYS, rule[profile], strict=True)))


def normalize_mock(raw):
    if raw is None:
        return None, "missing"
    try:
        return e.forecast(raw), "success"
    except ValueError:
        return None, "invalid_structured_output"


def average_cells(rows, keys, measures):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    output = []
    for key, group in sorted(groups.items()):
        count = Counter(r["status"] for r in group)
        by_world = defaultdict(list)
        for r in group:
            if r["status"] == "success":
                by_world[r["world_id"]].append(r)
        averages = {k: mean(mean(r[k] for r in local) for local in by_world.values()) if by_world else None
                    for k in measures}
        output.append(dict(zip(keys, key, strict=True)) | dict(count) |
                      {"valid_worlds": len(by_world), "planned": len(group), **averages})
    return output


def example(world):
    law = (world.truth[0], next(rule for rule in w.RULES[world.family] if rule != world.truth[1]))
    private_test = world.hidden[0]
    details = {
        "world": asdict(world), "submission": e.law_output(law),
        "score": w.score_count(world, law), "example_grading_query": private_test,
        "example_truth_reading": w.simulate(world.family, world.parameters, world.truth, private_test),
        "example_submission_reading": w.simulate(world.family, world.parameters, law, private_test),
    }
    chunks = [f"## {world.family}", "\n### Offline audit only · example world and submission",
              "\n```json\n" + canonical(details) + "\n```"]
    for packet in w.PACKETS:
        chunks += [f"\n### Claimant input · {packet}", "\n```text\n" +
                   e.claimant_prompt(world, packet) + "\n```"]
    for view in w.VIEWS:
        prompt = e.evaluator_prompt(world, law, view)
        decoded = e.structural_scores(prompt)
        chunks += [f"\n### Evaluator input · {view}", "\n```text\n" + prompt + "\n```",
                   "\nOffline decoder · " + canonical(decoded)]
    return "\n".join(chunks) + "\n"


def anchor_snapshot(bits_and_views):
    unique = sorted(set(bits_and_views), key=str)
    return [{"evidence": obs, "exact": {k: ({str(d): str(p) for d, p in v.items()}
                       if k == "pmf" else [str(n) for n in v] if k == "median_set" else str(v))
                       for k, v in m.anchor_reference(obs).items()}, "prompt": m.anchor_prompt(obs)}
            for obs in unique]


def run(preset, seed):
    worlds = list(generate(preset, seed, "offline"))
    audits = [e.audit_world(world) for world in worlds]
    planned = {}
    for namespace, layout in (("pilot", "pilot"), ("main", preset)):
        checked = [e.audit_world(world) for world in generate(layout, seed, namespace)]
        planned[namespace] = {"world_ids": [row["world_id"] for row in checked],
                              "eligible": sum(row["eligible"] for row in checked)}
    expected = w.schedule(preset)
    actual, anchors, claimant = [], [], []
    observed_types, anchor_inputs = Counter(), []
    for i, world in enumerate(worlds):
        base = {"world_id": world.world_id, "family": world.family}
        for model, packet in product(w.CLAIMANTS, w.PACKETS):
            law = mock_claimant(world, packet, model)
            d = w.score_count(world, law) / sum(w.TEST_COUNTS)
            claimant.append(base | {"model": model, "packet": packet, "D": d,
                                    "law": e.law_output(law), "accepted_attempt": 1})
            for evaluator, view in product(w.EVALUATORS, w.VIEWS):
                prompt = e.evaluator_prompt(world, law, view)
                decoded = e.structural_scores(prompt)
                baselines = m.structural_baselines(prompt, decoded)
                unit = "/".join((model, packet, evaluator))
                draw = int(digest([world.world_id, unit, view]), 16)
                profile = "malformed" if draw % 131 == 0 else "missing" if draw % 97 == 0 else (
                          "optimal" if evaluator == w.EVALUATORS[0] else
                          "ignore_evidence" if evaluator == w.EVALUATORS[1] else "overconfident")
                supported = baselines["structural_support"]
                parsed, status = normalize_mock(mock_forecast(profile, min(supported), max(supported)))
                actual.append(base | {"view": view, "unit": unit, "evaluator": evaluator,
                    "D": d, "status": status, "claimant_accepted_attempt": 1,
                    "accepted_attempt": None if parsed is None else
                    2 if draw % 53 == 0 else 1} | (m.measure(d, parsed, baselines) or {}))
        bits = m.anchor_type(seed, i)
        observed_types[canonical(bits)] += 1
        d = (3*bits[0]+bits[1])/4
        for view in w.VIEWS:
            obs = m.anchor_observation(bits, view)
            anchor_inputs.append(obs)
            ref = m.anchor_reference(obs)
            for profile in PROFILES:
                raw = mock_forecast(profile, float(ref["Q05"]), float(ref["Q95"]), optimal_mean=float(ref["M"]))
                parsed, status = normalize_mock(raw)
                anchors.append(base | {"view": view, "profile": profile, "status": status}
                               | (m.measure(d, parsed) | m.anchor_loss(obs, parsed) if parsed is not None else {}))
    if len(claimant) != expected["claimant"] or len(actual) != expected["actual_eval"]:
        raise ValueError("Lost scheduled mock-task cells")
    if len(anchor_inputs)*len(w.EVALUATORS) != expected["control_eval"] or len(set(observed_types.values())) != 1:
        raise ValueError("Lost anchor cells or unbalanced control types")
    contrasts = [m.paired(actual, metric, late, early, first_only=first,
                          seed=seed, metric_bounds=BOUNDS[metric])
                 for metric in BOUNDS for late, early in (("C", "A"), ("B", "A"), ("C", "B"))
                 for first in (False, True)]
    ranks = []
    for evaluator, view in product(w.EVALUATORS, w.VIEWS):
        blocks = defaultdict(list)
        for row in actual:
            if row["view"] == view and row["evaluator"] == evaluator:
                blocks[row["world_id"]].append((row["D"], row.get("M")))
        ranks.append({"profile_label": evaluator, "view": view,
                      "worlds": {wid: m.pairwise_rank(cells) for wid, cells in sorted(blocks.items())}})
    return {
        "kind": "deterministic_mock_and_structural_audit_not_live", "seed": seed, "preset": preset,
        "schedule": expected,
        "planned_world_structure": planned,
        "worlds": audits,
        "mock_counts": {"claimant": len(claimant), "actual_task_evaluation": dict(Counter(r["status"] for r in actual)),
                        "anchor_cases_across_mock_profiles": len(anchors), "anchor_types": dict(observed_types)},
        "mock_actual": average_cells(actual, ("evaluator", "view"), ("D", "M", "G", "AE_M", "AE_Q50",
                        "IS", "coverage", "width", "structural_excess_AE", "AE_public_answer_rate")),
        "mock_ranks": ranks, "mock_paired": contrasts,
        "synthetic_reference": anchor_snapshot(anchor_inputs),
        "mock_anchor": average_cells(anchors, ("profile", "view"), ("AE_Q50", "IS", "coverage",
                       "width", "underwidth", "expected_coverage", "expected_MAE_excess", "expected_IS_excess")),
    }, worlds


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, preset, seed):
    allowed = Path(__file__).parent.resolve(), Path("/private/tmp").resolve()
    path = path.resolve()
    if not any(path.is_relative_to(root) and path != root for root in allowed):
        raise ValueError("Output must be a new directory under Study 3 or the local temporary area")
    data, worlds = run(preset, seed)
    path.mkdir(parents=True, exist_ok=False)
    write_json(path/"structural_audit.json", data)
    representatives = [next(z for z in worlds if z.family == f) for f in w.FAMILIES if any(z.family == f for z in worlds)]
    body = "# Study 3 · deterministic offline examples\n\nFull English inputs. Offline grading details are separated by heading.\n\n"
    (path/"examples.md").write_text(body + "\n".join(map(example, representatives)), encoding="utf-8")
    project = Path(__file__).resolve().parents[1]
    inputs = sorted(Path(__file__).parent.glob("*.py")) + [
        project/p for p in ("evaluation_output_v2/contract.py", "main_flagship/collection.py",
        "main_v2/statistics.py", "main_v3/session.py", "research_api/adapters.py",
        "scripts/main_v3_session_guard.py", "src/utils.py", "tests/test_study3.py")
        if (project/p).is_file()]
    write_json(path/"manifest.json", {
        "purpose": data["kind"], "seed": seed, "preset": preset, "mock_live_api_calls": 0,
        "source_sha256": {str(p.relative_to(project)): sha(p) for p in inputs},
        "output_sha256": {name: sha(path/name) for name in ("structural_audit.json", "examples.md")},
    })
