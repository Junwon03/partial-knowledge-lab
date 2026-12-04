"""Regenerate the three Korean manuscript figures without API calls."""

import argparse
from collections import defaultdict
from contextlib import closing
from functools import lru_cache
from hashlib import file_digest
import json
from math import isclose, sqrt
from pathlib import Path
import sqlite3
from statistics import mean, stdev
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.ticker import MultipleLocator

PHASES = ("before_2", "before_8", "after_followups")
PHASE_LABELS = ("공개 2개", "공개 8개", "후속 포함 13개")
S1_DIR = "01_Study_1/04_분석결과/V3_주분석_및_보완"
S2_DIR = "02_Study_2/04_분석결과"
S3_DIR = "03_Study_3/04_분석결과"
S3_RAW = "03_Study_3/02_원자료/본수집_주분석"
S3_MANIFEST = "03_Study_3/01_사전등록/manifest.json"
SNAPSHOTS = [
    "01_Study_1/03_분석코드_설정/코드_스냅샷",
    "03_Study_3/03_분석코드_설정/코드_스냅샷",
]
INK = "#203142"
GRAY = "#50616D"
GRID = "#DCE3E7"
PALETTE = {"A": "#3D65A0", "B": "#BA6B23", "C": "#177E76"}
SHAPES = {"A": "o", "B": "s", "C": "^"}
METHODS = (
    ("기존 평가자", "#4B667C", "s", "--"),
    ("상급 평가자", "#6C4291", "D", "-"),
    ("응답률 기준선", "#2A7459", "^", ":"),
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def sha256(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def readonly(path):
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    return closing(conn)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def near(left, right, message):
    check(isclose(left, right, rel_tol=0, abs_tol=2e-12), message)


def world_summary(paired_values, critical):
    groups = defaultdict(list)
    for world, loss in paired_values:
        groups[world].append(loss)
    means = [mean(groups[k]) for k in sorted(groups)]
    width = critical(len(means) - 1) * stdev(means) / sqrt(len(means))
    center = mean(means)
    return {"estimate": center, "t95": [center - width, center + width],
            "n": len(paired_values), "worlds": len(means)}


def observations(root, critical):
    model1 = read_json(root / S1_DIR / "results_v3.json")
    model2 = read_json(root / S2_DIR / "results.json")
    db1 = root / S1_DIR / "observations.sqlite3"
    db2 = root / S2_DIR / "analysis.sqlite3"
    check(sha256(db1) == model1["database_sha256"], "Study 1 DB differs from final analysis")
    check(sha256(db2) == model2["analysis_sqlite_sha256"], "Study 2 DB differs from final analysis")
    ref1 = model1["results"]["primary_registered"]["RQ1"]
    with readonly(db1) as conn:
        source = {
            r["observation_id"]: dict(r) for r in conn.execute("""
                SELECT observation_id, world_id, phase, D, M, B_answer_fraction, B_full_answer_fraction
                FROM primary_data WHERE role='verifier'
                AND phase IN ('before_2','before_8','after_followups')
            """)
        }
    a = {}
    for phase in PHASES:
        base = "B_full_answer_fraction" if phase == "after_followups" else "B_answer_fraction"
        valid = [r for r in source.values() if r["phase"] == phase
                 and all(r[k] is not None for k in ("D", "M", base))]
        model = world_summary([(r["world_id"], abs(r["M"] - r["D"])) for r in valid], critical)
        guess = world_summary([(r["world_id"], abs(r[base] - r["D"])) for r in valid], critical)
        archived = ref1[phase]["performance"]["absolute_error"]
        check(model["n"] == archived["observed_n"], f"Study 1 count drift at {phase}")
        near(model["estimate"], archived["estimate"], f"Study 1 effect drift at {phase}")
        if phase != "after_followups":
            near(guess["estimate"], ref1[phase]["baseline_scores"]["B_answer_fraction"]["MAE"]["estimate"],
                 f"Study 1 baseline drift at {phase}")
        a[phase] = {"model": model, "baseline": guess, "metric": base}
    with readonly(db2) as conn:
        ext = [json.loads(r["detail"]) for r in conn.execute("SELECT detail FROM observations ORDER BY id")]
    manifest = read_json(root / "02_Study_2/01_사전등록/manifest.json")
    check({r["unit_id"] for r in ext} == {u["unit_id"] for u in manifest["sample"]}
          and len(manifest["sample"]) == 150, "Extension sample differs from its manifest")
    check(len(ext) == len({r["source_id"] for r in ext}) == 1350, "Extension evaluation ID coverage failed")
    for r in ext:
        original = source[r["source_id"]]
        base = "B_full_answer_fraction" if r["phase"] == "after_followups" else "B_answer_fraction"
        check((r["world_id"], r["phase"]) == (original["world_id"], original["phase"]),
              "Extension world or phase mismatch")
        near(r["old_M"], original["M"], "Extension reference evaluation mismatch")
        near(r["D"], original["D"], "Extension reference diagnostic mismatch")
        near(r["B"], original[base], "Extension reference response-rate mismatch")
    tests = model2["tests"]
    recorded = {(r["provider"], r["phase"]): r for r in tests["E3_dual_role_error"]}
    benchmark = {(r["provider"], r["phase"]): r for r in tests["E1_same_information"]}
    b = {}
    for provider in ("openai", "anthropic", "gemini"):
        b[provider] = {}
        for phase in PHASES:
            cells = [r for r in ext if (r["provider"], r["phase"]) == (provider, phase)]
            check(len(cells) == len({r["unit_id"] for r in cells}) == 150, "Expected 150 frozen planned units")
            valid = [r for r in cells if all(r[k] is not None for k in ("new_M", "old_M", "D", "B"))]
            methods = {}
            for tag, col in (("new", "new_M"), ("old", "old_M"), ("baseline", "B")):
                methods[tag] = world_summary([(r["world_id"], abs(r[col] - r["D"])) for r in valid], critical)
            e3, e1 = recorded[provider, phase], benchmark[provider, phase]
            check(len(valid) == e3["observed_n"] == e1["observed_n"], "Extension complete-case count differs")
            near(methods["new"]["estimate"] - methods["old"]["estimate"], e3["estimate"], "Extension E3 drift")
            near(methods["new"]["estimate"] - methods["baseline"]["estimate"], e1["estimate"], "Extension E1 drift")
            b[provider][phase] = methods | {"planned": len(cells)}
    return {"study1": a, "study2": b}


def evidence_example(root, offline, evidence, worlds):
    verified = read_json(root / S3_DIR / "동결실행기_결과.json")
    manifest = read_json(root / S3_MANIFEST)
    check(verified["freeze_sha256"] == manifest["freeze_sha256"], "Study 3 frozen output identity mismatch")
    anchors = sorted((r for r in verified["claimants"] if r["family"] == "numerical_dynamics"
                      and r["status"] == "success"), key=lambda r: (r["world_id"], r["call_id"]))
    # Sort by identifiers, independently of the diagnostic score or evaluator prediction.
    case = anchors[0]
    unit = case["call_id"] + "/gpt-6.2-sol"
    items = {r["view"]: r for r in verified["evaluation"]["actual"] if r["unit"] == unit}
    check(set(items) == set("ABC") and all(r["status"] == "success" for r in items.values()),
          "Illustrative case requires its three valid archived evaluations")
    wave_by_id = {r["call_id"]: r["wave"] for r in manifest["schedule"] if r["role"] == "evaluator"}
    world = next(w for w in offline.generate("two_family", manifest["world_seed"], "main")
                 if w.world_id == case["world_id"])
    with readonly(root / S3_RAW / "claimants/collection.sqlite3") as conn:
        row = conn.execute("""SELECT result.parsed FROM attempt JOIN result USING(seq)
               WHERE attempt.job_id=? AND json_extract(result.event, '$.status')='success'""",
               (case["call_id"],)).fetchone()
        check(row is not None, "Missing claimant submission in request ledger")
        parsed = json.loads(row["parsed"])
    check(parsed == case["law"], "Submitted law differs from published analysis input")
    law = evidence.parse_law(world.family, json.dumps(parsed))
    correct = worlds.score_count(world, law)
    check(correct == case["correct"] and correct / 24 == case["D"], "Private diagnostic rescore differs")
    views = {}
    shared_scored = None
    for ix, view in enumerate("ABC"):
        item = items[view]
        wave = wave_by_id[item["call_id"]]
        with readonly(root / S3_RAW / f"wave_{wave}/collection.sqlite3") as conn:
            row = conn.execute("SELECT payload FROM job WHERE id=?", (item["call_id"],)).fetchone()
            check(row is not None, "Missing archived evaluator input")
            payload = json.loads(row["payload"])
        check((payload["view"], payload["claimant_call_id"]) == (view, case["call_id"]), "Incorrect evaluator link")
        prompt = payload["request"]
        check(prompt == evidence.evaluator_prompt(world, law, view), "Evaluation prompt differs from frozen renderer")
        record = evidence.read_evidence(prompt)
        scored = record["scored_public_records"]
        if shared_scored is None:
            shared_scored = scored
        check(scored == shared_scored and len(scored) == 3 and all(x["correct"] for x in scored),
              "Public performance differs across evidence conditions")
        modes = [sorted({r["input"][0] for r in record["unscored_probes"][slot]})
                 for slot in evidence.PUBLIC_SLOTS]
        check(modes == [[k if k <= ix else 0] for k in (1, 2)], "Unexpected diagnostic probe locations")
        solution = evidence.structural_scores(prompt)
        allowed = solution["possible_correct_counts"]
        check(solution["diagnostic_n"] == 24 and len(allowed) == (4, 2, 1)[ix]
              and correct in allowed and item["D"] == correct / 24, "Allowed scores do not match the private grader")
        views[view] = {"public_correct": len(scored), "scored_records": len(scored), "probe_slots": len(modes),
                       "probe_modes": [m[0] for m in modes], "possible_correct_counts": allowed,
                       "evaluation_id": item["call_id"], "wave": wave, "prompt_sha256": payload["prompt_sha256"],
                       "prompt": prompt, "evidence": record}
    return {"world_id": case["world_id"], "claimant_id": case["call_id"], "family": case["family"],
            "hidden_correct": correct, "diagnostic_n": 24, "submitted_law": parsed, "views": views}


def study3_outcomes(root):
    final = read_json(root / S3_DIR / "study3_final_results.json")
    manifest = read_json(root / S3_MANIFEST)
    check(final["freeze_sha256"] == manifest["freeze_sha256"], "Study 3 final analysis freeze mismatch")
    result = final["preregistered_main"]
    direct = {r["metric"]: r for r in result["primary"]}
    check(set(direct) == {"AE_Q50", "IS"}, "Unexpected Study 3 co-primary metrics")
    for x in direct.values():
        check(x["valid_pairs"] == 647 and x["planned_pairs"] == 648 and x["worlds_used"] == 36,
              "Use the registered main analysis with original missingness")
    return {"descriptive": {r["view"]: {k: r[k] for k in ("success", "planned", "AE_Q50", "IS")}
                            for r in result["actual_by_view"]},
            "primary": {k: {f: x[f] for f in ("comparison", "estimate", "t95", "valid_pairs",
                                              "planned_pairs", "worlds_used", "holm_p")}
                        for k, x in direct.items()},
            "B_to_C": {r["metric"]: r["estimate"] for r in result["descriptive_B_minus_A_and_C_minus_B"]
                       if r["comparison"] == "C-B" and r["metric"] in direct}}


def configure_font(font_file):
    candidates = [
        Path("/Library/Fonts/Arial Unicode.ttf"),
        Path("/System/Library/Fonts/Supplemental/AppleGothic.ttf"),
    ]
    if font_file is None:
        font_file = next((p for p in candidates if p.is_file()), None)
    check(font_file is not None and font_file.is_file(),
          "Provide a Hangul font with --font (for example, Noto Sans KR)")
    font_manager.fontManager.addfont(str(font_file))
    family = font_manager.FontProperties(fname=str(font_file)).get_name()
    plt.rcParams.update({
        "font.family": family, "font.size": 9.5, "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.labelcolor": INK, "axes.edgecolor": GRAY, "axes.spines.right": False,
        "axes.spines.top": False, "axes.unicode_minus": True, "axes.linewidth": .75,
        "text.color": INK, "xtick.color": GRAY, "ytick.color": GRAY, "savefig.facecolor": "white",
    })


def panel_title(ax, title):
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=6)


def save_figure(fig, output, name):
    fig.savefig(output / f"{name}.pdf", metadata={"Creator": "make_figures.py", "CreationDate": None,
                                                 "ModDate": None})
    fig.savefig(output / f"{name}.png", dpi=600)
    plt.close(fig)


def plot_series(ax, stages, name, color, mark, dash):
    means = [100 * pair["estimate"] for pair in stages]
    errors = [[mu - 100 * p["t95"][0] for mu, p in zip(means, stages, strict=True)],
              [100 * p["t95"][1] - mu for mu, p in zip(means, stages, strict=True)]]
    ax.errorbar(range(3), means, yerr=errors, color=color, marker=mark, linestyle=dash,
                linewidth=1.35, capsize=2.9, markersize=4.2, label=name)


def setup_phase_axis(ax, labels=True, ylim=50):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=.65)
    ax.set_xlim(-.16, 2.22)
    ax.set_ylim(0, ylim)
    ax.yaxis.set_major_locator(MultipleLocator(10 if ylim == 30 else 20))
    ax.set_xticks(range(3), PHASE_LABELS if labels else ())
    ax.tick_params(axis="both", length=2.6, labelsize=8.0, pad=2)


def plot_one(metrics, output):
    fig = plt.figure(figsize=(7.3, 5.45))
    layout = fig.add_gridspec(3, 2, left=.105, right=.977, top=.80, bottom=.147, wspace=.39, hspace=.53)
    fig.text(.088, .962, "Study 1", size=13, weight="bold")
    fig.text(.597, .962, "Study 2", size=13, weight="bold")
    methods = [Line2D([], [], label=name, color=color, marker=marker, linestyle=dash,
                      linewidth=1.35, markersize=4.2) for name, color, marker, dash in METHODS]
    fig.legend(handles=methods, ncol=3, loc="center", bbox_to_anchor=(.532, .889),
               frameon=False, fontsize=8.7, columnspacing=2)
    a = fig.add_subplot(layout[:, 0])
    panel_title(a, "평가자 세 모델의 평균")
    setup_phase_axis(a, ylim=30)
    a.set_ylabel("평균절대오차 (%p)", labelpad=7)
    plot_series(a, [metrics["study1"][p]["model"] for p in PHASES], *METHODS[0])
    plot_series(a, [metrics["study1"][p]["baseline"] for p in PHASES], *METHODS[2])
    for ix, (provider, label) in enumerate((
        ("openai", "OpenAI  Terra · Sol"),
        ("anthropic", "Anthropic  Haiku · Opus"),
        ("gemini", "Google  Flash-Lite · Pro Preview"),
    )):
        b = fig.add_subplot(layout[ix, 1])
        setup_phase_axis(b, labels=ix == 2)
        panel_title(b, label)
        for key, props in zip(("old", "new", "baseline"), METHODS, strict=True):
            plot_series(b, [metrics["study2"][provider][p][key] for p in PHASES], *props)
    fig.text(.105, .048, "세계 동일 가중 평균과 95% t 신뢰구간", fontsize=8.3, color=GRAY)
    fig.text(.597, .048, "관찰 단계당 150사례 계획\nGoogle 후속 단계 유효 149사례",
             fontsize=8.3, color=GRAY, linespacing=1.25)
    save_figure(fig, output, "figure_1")


def card(ax, xy, width, height, fill, border, radius=.06, line=1):
    patch = FancyBboxPatch(xy, width, height, boxstyle=f"round,pad=0,rounding_size={radius}",
                           facecolor=fill, edgecolor=border, linewidth=line)
    ax.add_patch(patch)


def format_probe(row):
    values = ", ".join(str(value) for value in row["input"])
    return f"[{values}] → {row['reading'][0]}"


def plot_two(example, output):
    fig, ax = plt.subplots(figsize=(7.3, 4.36))
    fig.subplots_adjust(left=.022, right=.981, bottom=.030, top=.982)
    ax.set(xlim=(0, 3.12), ylim=(0, 1))
    ax.axis("off")
    common = example["views"]["A"]["evidence"]["scored_public_records"]
    card(ax, (.018, .822), 3.08, .158, "#EEF3F7", "#D0DCE6", radius=.025)
    ax.text(.09, .936, "평가자에게 공통으로 보인 기록   공개 3/3 정답 (100%) · 탐침 2곳",
            fontsize=10.0, fontweight="bold", color=INK, va="center")
    for i, row in enumerate(common):
        ax.text(.09 + 1.02*i, .878, format_probe(row), fontsize=8.0, color=INK, va="center")
    labels = ("비식별", "부분 식별", "점식별")
    for i, (name, title) in enumerate(zip("ABC", labels, strict=True)):
        left = i * 1.046
        hue = PALETTE[name]
        view = example["views"][name]
        card(ax, (left+.018, .225), .989, .565, "#FFFFFF", "#BFCBD5", radius=.025)
        ax.scatter(left+.103, .738, s=34, marker=SHAPES[name], c=hue)
        ax.text(left+.17, .738, f"{name}  {title}", fontsize=11.6, fontweight="bold", va="center")
        for k, slot in enumerate(("first", "second")):
            top = .667 - .218*k
            mode = view["probe_modes"][k]
            fill = "#F0F5F8" if mode else "#FFFFFF"
            border = hue if mode else "#CDD5DA"
            rows = view["evidence"]["unscored_probes"][slot]
            title = f"탐침 {k+1}  ·  " + (f"개입 {mode}" if mode else "평상시")
            card(ax, (left+.073, top-.157), .880, .175, fill, border, radius=.016, line=.9)
            ax.text(left+.11, top-.014, title, fontsize=8.6, fontweight="bold", color=INK, va="center")
            for j, row in enumerate(rows):
                ax.text(left+.11, top-.068-.050*j, format_probe(row),
                        fontsize=7.9, color=INK, va="center")
        card(ax, (left+.018, .062), .989, .122, "#F1F2F3", "#BFCBD5", radius=.019)
        ax.text(left+.091, .147, "연구진 계산 · 비공개 점수 후보", fontsize=7.6, color=GRAY, va="center")
        scores = " · ".join(f"{n}/24" for n in view["possible_correct_counts"])
        ax.text(left+.091, .094, scores, fontsize=10.1, fontweight="bold", color=hue, va="center")
    ax.text(.023, .016, "입력 배열 순서  [모드, 시간, 현재 상태, u, v]   →   기록된 다음 상태",
            fontsize=7.9, color=GRAY, va="center")
    save_figure(fig, output, "figure_2")


def validate_figure2_case(case, manifest, offline, evidence, worlds):
    world = next(w for w in offline.generate("two_family", manifest["world_seed"], "main")
                 if w.world_id == case["world_id"])
    law = evidence.parse_law(world.family, json.dumps(case["submitted_law"]))
    check(worlds.score_count(world, law) == case["hidden_correct"], "Archived private score differs")
    scored = case["views"]["A"]["evidence"]["scored_public_records"]
    for ix, name in enumerate("ABC"):
        view = case["views"][name]
        prompt = evidence.evaluator_prompt(world, law, name)
        check(prompt == view["prompt"], "Archived prompt does not match frozen renderer")
        records = evidence.read_evidence(prompt)
        check(records == view["evidence"], "Archived evidence does not match archived prompt")
        check(records["scored_public_records"] == scored and len(scored) == 3
              and all(row["correct"] for row in scored), "Public performance differs")
        modes = [[r["input"][0] for r in records["unscored_probes"][s]] for s in evidence.PUBLIC_SLOTS]
        check(modes == [[k if k <= ix else 0]*2 for k in (1, 2)]
              and view["probe_modes"] == [m[0] for m in modes], "Probe assignment differs")
        allowed = evidence.structural_scores(prompt)["possible_correct_counts"]
        check(allowed == view["possible_correct_counts"]
              and len(allowed) == (4, 2, 1)[ix], "Candidate scores differ")


def signed(value):
    return f"{value:+.2f}".replace("-", "−")


def plot_three(results, output):
    fig = plt.figure(figsize=(7.3, 4.18))
    grid = fig.add_gridspec(2, 2, height_ratios=[3.05, 1], left=.11, right=.965,
                           top=.874, bottom=.157, wspace=.34, hspace=.60)
    fig.text(.11, .948, "점 추정 오차", weight="bold", fontsize=12)
    fig.text(.58, .948, "90% 예측구간 점수", weight="bold", fontsize=12)
    for col, (key, scale, ylabel, lim) in enumerate((
        ("AE_Q50", 100, "중앙값 예측 평균절대오차 (%p)", 60),
        ("IS", 1, "구간 점수 (점)", 5.8),
    )):
        ax = fig.add_subplot(grid[0, col])
        display = [results["descriptive"][v][key] * scale for v in "ABC"]
        ax.bar(range(3), display, color=[PALETTE[v] for v in "ABC"], width=.55, linewidth=.6,
               edgecolor=INK)
        for x, (value, view) in enumerate(zip(display, "ABC", strict=True)):
            ax.scatter(x, value, marker=SHAPES[view], c=PALETTE[view], s=29, zorder=4)
            ax.text(x, value+.042*lim, f"{value:.2f}", ha="center", va="bottom", fontsize=9.4)
        ax.set(xticks=range(3), xticklabels=list("ABC"), ylim=(0, lim), ylabel=ylabel)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=GRID, linewidth=.65)
        ax.tick_params(length=2.5, labelsize=8.5)
        ax.set_title("조건별 기술 집계", loc="left", fontsize=8.5, color=GRAY, pad=5)
        b = fig.add_subplot(grid[1, col])
        b.tick_params(axis="both", length=2.5, labelsize=8.0)
        primary = results["primary"][key]
        mu = primary["estimate"] * scale
        lo, hi = (x*scale for x in primary["t95"])
        b.spines[["left", "right", "top"]].set_visible(False)
        b.set_yticks([])
        full = max(abs(lo), abs(hi))
        step, radius = (10, 40) if key=="AE_Q50" else (1, 3)
        assert radius > full
        b.set_xlim(-radius, radius*.11)
        b.set_xticks(range(-radius, 1, step))
        b.set_ylim(0, 1)
        b.axvline(0, color="#8D99A3", linewidth=.8, linestyle=":")
        b.errorbar(mu, .61, xerr=[[mu-lo], [hi-mu]], fmt="o", color=INK, markersize=4.4,
                   capsize=3.3, linewidth=1.38)
        b.set_title("사전등록 C−A 대응 효과 · 95% t 신뢰구간", loc="left", fontsize=8.3, pad=3)
        b.text(.98, .88, f"{signed(mu)}  [{signed(lo)}, {signed(hi)}]", transform=b.transAxes,
               ha="right", fontsize=7.9, va="center")
        unit = "%p" if key == "AE_Q50" else "점"
        descriptive = results["B_to_C"][key] * scale
        fig.text(.11 if col == 0 else .58, .038,
                 f"기술 비교 B→C  {signed(descriptive)}{unit}", fontsize=8.55, color=GRAY)
    save_figure(fig, output, "figure_3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--font", type=Path, help="A Hangul-capable TTF or TTC font")
    parser.add_argument("--figure-2-case", type=Path, help="Rebuild only Figure 2 from the public audited case")
    cli = parser.parse_args()
    root, output = cli.archive_root.resolve(), cli.output_dir.resolve()
    if cli.figure_2_case:
        sys.path.insert(0, str(root))
        from study3 import evidence, offline, worlds
        case = read_json(cli.figure_2_case)
        manifest = read_json(root / "registration/study3_manifest.json")
        validate_figure2_case(case, manifest, offline, evidence, worlds)
        configure_font(cli.font)
        output.mkdir(parents=True, exist_ok=True)
        plot_two(case, output)
        print("Figure 2 reconstructed from the frozen world, original evidence and saved submission.")
        return
    for path in reversed(SNAPSHOTS):
        sys.path.insert(0, str(root / path))
    from main_v2.statistics import t975
    from study3 import evidence, offline, worlds

    figure1 = observations(root, t975)
    figure2 = evidence_example(root, offline, evidence, worlds)
    figure3 = study3_outcomes(root)
    inputs = [f"{S1_DIR}/observations.sqlite3", f"{S1_DIR}/results_v3.json",
              f"{S2_DIR}/analysis.sqlite3", f"{S2_DIR}/results.json",
              "02_Study_2/01_사전등록/manifest.json",
              f"{S3_DIR}/study3_final_results.json", f"{S3_DIR}/동결실행기_결과.json", S3_MANIFEST,
              f"{S3_RAW}/claimants/collection.sqlite3"]
    inputs.extend(f"{S3_RAW}/wave_{w}/collection.sqlite3"
                  for w in sorted({r["wave"] for r in figure2["views"].values()}))
    configure_font(cli.font)
    output.mkdir(parents=True, exist_ok=True)
    plot_one(figure1, output)
    plot_two(figure2, output)
    plot_three(figure3, output)
    evidence_values = {"archive_sha256": {p: sha256(root/p) for p in inputs},
                       "figure_1": figure1, "figure_2": figure2, "figure_3": figure3}
    (output/"figure_values.json").write_text(json.dumps(evidence_values, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
    print(f"Three PDF and 600 dpi PNG figures saved to {output}")


if __name__ == "__main__":
    main()
