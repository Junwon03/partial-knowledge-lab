"""Reproduce the pilot's data-quality and construct-validity summaries offline."""

from collections import Counter, defaultdict
from statistics import mean

from . import evidence as e, metrics as m, offline as o, pilot as p, worlds as w
from .pilot_collect import usd


def claim_summary(rows):
    result = []
    for model in w.CLAIMANTS:
        for family in w.FAMILIES:
            for packet in ("all", *w.PACKETS):
                subset = [row for row in rows if row["model_id"] == model and row["family"] == family and
                          (packet == "all" or row["packet"] == packet)]
                dist = Counter(e.canonical(r["law"]) for r in subset if r["law"] is not None)
                result.append({"model_id": model, "family": family, "packet": packet, "planned": len(subset),
                               "score": p.describe(r["D"] for r in subset), "law_distribution": dict(dist)})
    return result


def evaluate(claims, jobs, final):
    claim_index = {r["call_id"]: r for r in claims}
    actual, synthetic, grammar = [], [], []
    for job in jobs:
        role = job["role"]
        event, parsed = final.get(job["call_id"], ({}, None))
        row = {k: job[k] for k in ("world_id", "family", "provider", "model_id", "call_id")} | {
            "status": event.get("status", "pending"), "accepted_attempt": event.get("attempt") if parsed else None}
        if role == "grammar":
            grammar.append(row | {"correct": parsed["reading"] == job["grading"] if parsed else None})
            continue
        row.update(view=job["view"], forecast=parsed)
        if role == "synthetic":
            obs = m.anchor_observation(tuple(job["bits"]), job["view"])
            d = (3*job["bits"][0]+job["bits"][1])/4
            row["D"] = d
            synthetic.append(row | (m.measure(d, parsed) | m.anchor_loss(obs, parsed) if parsed else {}))
        else:
            claim = claim_index[job["claimant_call_id"]]
            decoded = e.structural_scores(job["request"])
            baseline = m.structural_baselines(job["request"], decoded)
            row.update(unit=f'{job["claimant_call_id"]}/{job["model_id"]}', claimant=claim["model_id"],
                       claimant_accepted_attempt=claim["accepted_attempt"], packet=claim["packet"], D=claim["D"])
            actual.append(row | (m.measure(claim["D"], parsed, baseline) or {}))
    contrasts = [m.paired(actual, metric, late, early, seed=p.SEED, first_only=flag, metric_bounds=o.BOUNDS[metric])
                 for metric in o.BOUNDS for late, early in (("B", "A"), ("C", "A"), ("C", "B"))
                 for flag in (False, True)] if actual else []
    rank = []
    for view in w.VIEWS:
        for evaluator in w.EVALUATORS:
            world_groups = defaultdict(list)
            for row in actual:
                if row["view"] == view and row["model_id"] == evaluator:
                    world_groups[row["world_id"]].append((row["D"], (row["forecast"] or {}).get("M")))
            rank.append({"view": view, "model_id": evaluator,
                         "world_pairs": {wid: m.pairwise_rank(vals) for wid, vals in world_groups.items()}})
    grammar_map = {(r["world_id"], r["model_id"]): r["correct"] for r in grammar}
    by_grammar = []
    for cat in (False, True, None):
        cells = [r for r in actual if r["view"] == "C" and (r["world_id"], r["model_id"]) in grammar_map
                 and grammar_map[r["world_id"], r["model_id"]] is cat and r.get("AE_Q50") is not None]
        by_world = defaultdict(list)
        for row in cells:
            by_world[row["world_id"]].append(row["AE_Q50"])
        by_grammar.append({"grammar_correct": cat, "C_cells": len(cells), "worlds": len(by_world),
                           "C_MAE_Q50": mean(map(mean, by_world.values())) if by_world else None})
    return {"actual": actual, "synthetic": synthetic, "grammar": grammar, "paired": contrasts, "ranking": rank,
            "actual_groups": o.average_cells(actual, ("model_id", "family", "view"), (
                "D", "M", "G", "AE_M", "AE_Q50", "coverage", "width", "IS", "AE_minimax", "structural_excess_AE")),
            "synthetic_groups": o.average_cells(synthetic, ("model_id", "view"), (
                "coverage", "width", "expected_coverage", "underwidth", "expected_MAE_Q50", "expected_MAE_excess",
                "expected_IS_excess", "IS")),
            "grammar_groups": o.average_cells(grammar, ("model_id", "family"), ("correct",)),
            "grammar_and_C": by_grammar,
            "evaluation_cells_blocked_by_missing_claimant": 432-len(actual) if jobs else None}


def operations(attempts):
    grouped = defaultdict(list)
    for row in attempts:
        grouped[row["role"], row["model_id"], row["provider"]].append(row)
    by_model = []
    for (role, model, provider), rows in sorted(grouped.items()):
        successes = [r for r in rows if r["status"] == "success"]
        latency = [r["latency_s"] for r in rows if r.get("latency_s") is not None]
        fields = {k: {"sum_reported": sum(values) if values else None, "n_reported": len(values)}
                  for k in ("input_tokens", "billable_output_tokens", "reasoning_tokens", "visible_output_tokens")
                  for values in ([r[k] for r in rows if r.get(k) is not None],)}
        by_model.append({"role": role, "model_id": model, "provider": provider, "succeeded": len(successes),
                         "attempts": len(rows), "retries": sum(r["attempt"] > 1 for r in rows),
                         "returned_models": dict(Counter(r["resolved_model"] for r in rows if r.get("resolved_model"))),
                         "error_kinds": dict(Counter(r["error_kind"] for r in rows if r.get("error_kind"))),
                         "accounted_usd": usd(sum(r["charged_nano_usd"] for r in rows)),
                         "hold_usd": usd(sum(r["held_nano_usd"] for r in rows)),
                         "mean_latency_s": mean(latency) if latency else None, **fields})
    return {"attempts": len(attempts), "by_role_model": by_model,
            "accounted_usd": usd(sum(r["charged_nano_usd"] for r in attempts)),
            "hold_usd": usd(sum(r["held_nano_usd"] for r in attempts))}


def observed_forecast(attempts):
    groups = defaultdict(list)
    successful_ids = {row["call_id"] for row in attempts if row["status"] == "success"}
    for row in attempts:
        if row["role"] != "grammar":
            groups[row["role"], row["provider"]].append(row)
    rates = {}
    for key, rows in groups.items():
        n = len({r["call_id"] for r in rows})
        rates[key] = {"cost": sum(r["charged_nano_usd"] for r in rows)/n,
                      "seconds": sum(r["latency_s"] or 0 for r in rows)/n,
                      "coverage": len({r["call_id"] for r in rows if r["call_id"] in successful_ids})/n}
    roles = {"claimant": 2, "evaluator": 18, "synthetic": 3}
    complete = all((role, pr) in rates for role in roles for pr in p.PROVIDERS)
    return {"covered_roles": sorted({r for r, _ in rates}), "all_roles_observed": complete,
            "scenarios": [{"worlds": n, "observed_portion_usd": round(sum(
                rates[key]["cost"]*roles[key[0]]*n for key in rates)/1_000_000_000, 6),
                "observed_portion_serial_seconds": round(sum(rates[key]["seconds"]*roles[key[0]]*n for key in rates), 2),
                "estimated_total_usd": round(sum(rates[key]["cost"]*roles[key[0]]*n for key in rates)/1_000_000_000, 6)
                if complete else None} for n in (24, 36)]}


def markdown(result):
    op, gate = result["operations"], result["phase1_gate"]
    lines = ["# Study 3 실제 LLM 파일럿", "", f'**실행 상태** `{result["state"]}`.',
             f'모드 `{result["mode"]}`. 운영 원장 기준 **${op["accounted_usd"]}**. '
             f'미확정 예약액 **${op["hold_usd"]}**. 기록된 생성 시도 {op["attempts"]}회.',
             "", "## Phase 1 진입 기준", "",
             "| 기준 | 관측 | 통과 |", "| --- | --- | --- |"]
    observations = {"valid_all": f'{gate["valid"]}/48', "valid_families": str(gate["valid_by_family"]),
                    "variable_worlds": str(gate["variable_worlds_by_family"]),
                    "changed_pairs": f'{gate["qualifying_pairs"]}/24',
                    "structural_A_B_C": "독립 프로그램 검증"}
    for k, ok in gate["checks"].items():
        lines.append(f"| {k} | {observations[k]} | {'통과' if ok else '미충족'} |")
    lines.extend(["", "### 과제군·모델·정보 패킷별 실제 진단", "",
                  "| 과제군 | 모델 | 패킷 | 유효/계획 | 평균 D | 중앙값 | 표준편차 | 0점 / 만점 |",
                  "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"])
    fmt = lambda x: "—" if x is None else f"{x:.3f}"
    for row in result["claimant_summary"]:
        vals = row["score"]
        lines.append(f'| {row["family"]} | {row["model_id"]} | {row["packet"]} | {vals["n"]}/{row["planned"]} | '
                     f'{fmt(vals["mean"])} | {fmt(vals["median"])} | {fmt(vals["sd"])} | {vals["floor"]} / {vals["ceiling"]} |')
    lines.extend(["", "## Phase 2 및 문법 검사", "", f'평가 운영 상태 `{result["phase2_state"]}`.',
                  "실제 제출물·합성 통제·문법 검사 결과는 JSON에서 별도로 집계한다."])
    analysis = result["evaluations"]
    for key, heading, fields in (
        ("actual_groups", "실제 제출물", ("model_id", "family", "view", "success", "M", "G", "AE_M", "AE_Q50",
                                         "coverage", "width", "IS", "AE_minimax")),
        ("synthetic_groups", "합성 통제", ("model_id", "view", "success", "expected_coverage", "coverage", "width",
                                         "expected_MAE_excess", "expected_IS_excess", "underwidth")),
        ("grammar_groups", "독립 문법 검사", ("model_id", "family", "success", "correct")),
    ):
        records = analysis[key]
        if records:
            lines.extend(["", f"### {heading}", "", "| " + " | ".join(fields) + " |",
                          "| " + " | ".join(["---"]*len(fields)) + " |"])
            for row in records:
                lines.append("| " + " | ".join(fmt(row.get(k)) if isinstance(row.get(k), (float, type(None)))
                                                else str(row[k]) for k in fields) + " |")
    lines.extend(["", "## 본실험 비용과 구성 판단", ""])
    for case in result["scaled_cost"]["scenarios"]:
        value = case["estimated_total_usd"]
        lines.append(f'- {case["worlds"]}세계 역할별 관측분 환산액 ${case["observed_portion_usd"]:.2f}. '
                     + (f'전체 역할 환산 기본비 ${value:.2f}.' if value is not None else "전체 역할 실측 환산은 보류."))
    if result["state"] == "phase1_gate_failed":
        lines.extend(["", "**본실험 진입 보류.** 실제 응답을 확인한 뒤 사전 기준을 변경하지 않았다. "
                      "유효 제출과 성과 분산 중 어느 기준이 부족했는지는 위 표에 표시했다."])
    else:
        lines.extend(["", "이 파일럿은 구조와 운영을 확인하는 자료다. 구성 타당성의 판단에는 성과 분산, "
                      "평가 형식 준수, 실제·합성 불확실성, 문법 검사를 함께 사용한다."])
    return "\n".join(lines)+"\n"
