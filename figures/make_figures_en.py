"""Render the three English manuscript figures from the public reproduction package."""
import argparse
from pathlib import Path
import sys

from make_figures import (PHASES, INK, GRAY, GRID, PALETTE, SHAPES, Line2D,
    FancyBboxPatch, MultipleLocator, plt, font_manager, plot_series,
    signed, validate_figure2_case, world_summary)
from matplotlib.text import Text

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import reproduce
from main_v2.statistics import t975
from study3 import evidence, offline, worlds
PHASE_LABELS = ("2 public", "8 public", "8 + 5")
METHODS = (("Original evaluators", "#4B667C", "s", "--"),
           ("Higher-tier evaluators", "#6C4291", "D", "-"),
           ("Response-rate baseline", "#2A7459", "^", ":"))
MAC_FONTS = Path("/System/Library/Fonts/Supplemental")


def register_font(path, *, bold):
    if path is None:
        prop = font_manager.FontProperties(family="Times New Roman", weight="bold" if bold else "normal")
        path = Path(font_manager.findfont(prop, fallback_to_default=False))
    face = font_manager.get_font(str(path))
    if face.family_name != "Times New Roman" or ("bold" in face.style_name.lower()) != bold:
        raise ValueError(f"Expected Times New Roman {'Bold' if bold else 'Regular'}: {path}")
    font_manager.fontManager.addfont(str(path))
    return path



def panel_title(ax, title):
    ax.set_title(title, loc="left", fontsize=9.4, fontweight="bold", pad=4)

def setup_phase_axis(ax, labels=True, ylim=50):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=.65)
    ax.set_xlim(-.19, 2.19)
    ax.set_ylim(0, ylim)
    ax.yaxis.set_major_locator(MultipleLocator(10 if ylim==30 else 20))
    ax.set_xticks(range(3), PHASE_LABELS if labels else [""]*3)
    ax.tick_params(length=2.6, labelsize=8, pad=2)

def save_figure(fig, output, name, fonts):
    fig.canvas.draw()
    for item in fig.findobj(Text):
        bold = item.get_fontweight() in ("bold", 700)
        path = fonts[bold]
        prop = item.get_fontproperties().copy()
        prop.set_file(str(path))
        item.set_fontproperties(prop)
        assert Path(font_manager.findfont(prop)).samefile(path)
    fig.savefig(output / (name+"_en.pdf"), metadata={"CreationDate":None,"ModDate":None})
    fig.savefig(output / (name+"_en.png"), dpi=600)
    plt.close(fig)

def plot_one(metrics, output, fonts):
    fig = plt.figure(figsize=(6.1614, 4.60))
    layout = fig.add_gridspec(3, 2, left=.105, right=.977, top=.80, bottom=.147, wspace=.39, hspace=.53)
    fig.text(.088, .962, "Study 1", size=13, weight="bold")
    fig.text(.597, .962, "Study 2", size=13, weight="bold")
    methods = [Line2D([], [], label=name, color=color, marker=marker, linestyle=dash,
                      linewidth=1.35, markersize=4.2) for name, color, marker, dash in METHODS]
    fig.legend(handles=methods, ncol=3, loc="center", bbox_to_anchor=(.532, .889),
               frameon=False, fontsize=8.7, columnspacing=2)
    a = fig.add_subplot(layout[:, 0])
    panel_title(a, "Across three evaluators")
    setup_phase_axis(a, ylim=30)
    a.set_ylabel("Mean absolute error (pp)", labelpad=7)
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
    fig.text(.105, .048, "World-weighted means and 95% t CIs", fontsize=8.3, color=GRAY)
    fig.text(.597, .048, "150 planned cases per stage\nGoogle follow-up: 149 valid cases",
             fontsize=8.3, color=GRAY, linespacing=1.25)
    save_figure(fig, output, "figure_1", fonts)


def card(ax, xy, width, height, fill, border, radius=.06, line=1):
    patch = FancyBboxPatch(xy, width, height, boxstyle=f"round,pad=0,rounding_size={radius}",
                           facecolor=fill, edgecolor=border, linewidth=line)
    ax.add_patch(patch)


def format_probe(row):
    values = ", ".join(str(value) for value in row["input"])
    return f"[{values}] → {row['reading'][0]}"


def plot_two(example, output, fonts):
    fig, ax = plt.subplots(figsize=(6.1614, 3.68))
    fig.subplots_adjust(left=.022, right=.981, bottom=.030, top=.982)
    ax.set(xlim=(0, 3.12), ylim=(0, 1))
    ax.axis("off")
    common = example["views"]["A"]["evidence"]["scored_public_records"]
    card(ax, (.018, .822), 3.08, .158, "#EEF3F7", "#D0DCE6", radius=.025)
    ax.text(.09, .936, "Evaluator records   ·   3/3 public answers correct   ·   2 probe slots",
            fontsize=10.0, fontweight="bold", color=INK, va="center")
    for i, row in enumerate(common):
        ax.text(.09 + 1.02*i, .878, format_probe(row), fontsize=8.0, color=INK, va="center")
    labels = ("Ordinary only", "One intervention", "Two interventions")
    for i, (name, title) in enumerate(zip("ABC", labels, strict=True)):
        left = i * 1.046
        hue = PALETTE[name]
        view = example["views"][name]
        card(ax, (left+.018, .225), .989, .565, "#FFFFFF", "#BFCBD5", radius=.025)
        ax.scatter(left+.103, .738, s=34, marker=SHAPES[name], c=hue)
        ax.text(left+.17, .738, f"{name}  {title}", fontsize=9.8, fontweight="bold", va="center")
        for k, slot in enumerate(("first", "second")):
            top = .667 - .218*k
            mode = view["probe_modes"][k]
            fill = "#F0F5F8" if mode else "#FFFFFF"
            border = hue if mode else "#CDD5DA"
            rows = view["evidence"]["unscored_probes"][slot]
            title = f"Probe {k+1}  ·  " + (f"Intervention {mode}" if mode else "Ordinary")
            card(ax, (left+.073, top-.157), .880, .175, fill, border, radius=.016, line=.9)
            ax.text(left+.11, top-.014, title, fontsize=8.6, fontweight="bold", color=INK, va="center")
            for j, row in enumerate(rows):
                ax.text(left+.11, top-.068-.050*j, format_probe(row),
                        fontsize=8, color=INK, va="center")
        card(ax, (left+.018, .062), .989, .122, "#F1F2F3", "#BFCBD5", radius=.019)
        ax.text(left+.091, .147, "Derived possible scores (of 24)", fontsize=8, color=GRAY, va="center")
        scores = " · ".join(str(n) for n in view["possible_correct_counts"])
        ax.text(left+.091, .094, scores, fontsize=9.3, fontweight="bold", color=hue, va="center")
    ax.text(.023, .016, "[mode, time, current state, u, v] → recorded next state",
            fontsize=8, color=GRAY, va="center")
    save_figure(fig, output, "figure_2", fonts)


def plot_three(results, output, fonts):
    fig = plt.figure(figsize=(6.1614, 3.53))
    grid = fig.add_gridspec(2, 2, height_ratios=[3.05, 1], left=.11, right=.965,
                           top=.85, bottom=.157, wspace=.34, hspace=.77)
    fig.text(.11, .948, "Median prediction error", weight="bold", fontsize=12)
    fig.text(.58, .948, "90% interval score", weight="bold", fontsize=12)
    for col, (key, scale, ylabel, lim) in enumerate((
        ("AE_Q50", 100, "Mean absolute error (pp)", 60),
        ("IS", 1, "Interval score (points)", 5.8),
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
        ax.set_title("Descriptive condition means", loc="left", fontsize=8.5, color=GRAY, pad=5)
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
        b.set_title("Paired C − A (95% t CI)", loc="left", fontsize=8.3, pad=3)
        b.text(.98, .88, f"{signed(mu)}  [{signed(lo)}, {signed(hi)}]", transform=b.transAxes,
               ha="right", fontsize=8, va="center")
        unit = " pp" if key == "AE_Q50" else " points"
        descriptive = results["B_to_C"][key] * scale
        fig.text(.11 if col == 0 else .58, .038,
                 f"Descriptive B to C: {signed(descriptive)}{unit}", fontsize=8.55, color=GRAY)
    save_figure(fig, output, "figure_3", fonts)



def response_rate_field(phase):
    return "B_full_answer_fraction" if phase == "after_followups" else "B_answer_fraction"


def study1_and_2():
    originals = {
        row["observation_id"]: row for row in reproduce.read("data/study1.json")["primary"]
        if row["role"] == "verifier" and row["phase"] in PHASES
    }
    study1 = {}
    for phase in PHASES:
        field = response_rate_field(phase)
        valid = [row for row in originals.values() if row["phase"] == phase
                 and all(row[key] is not None for key in ("D", "M", field))]
        study1[phase] = {
            "model": summarize_errors(valid, "M"),
            "baseline": summarize_errors(valid, field),
        }

    extension = reproduce.read("data/study2.json")["observations"]
    sample = reproduce.read("registration/study2_manifest.json")["sample"]
    reproduce.require(len(extension) == len({row["source_id"] for row in extension}) == 1350,
                      "Study 2 source IDs are not unique or complete")
    reproduce.require(len(sample) == 150 and {u["unit_id"] for u in sample} ==
                      {row["unit_id"] for row in extension}, "Study 2 sample mismatch")
    for row in extension:
        original = originals[row["source_id"]]
        field = response_rate_field(row["phase"])
        reproduce.require(
            (row["world_id"], row["phase"], row["D"], row["old_M"], row["B"]) ==
            (original["world_id"], original["phase"], original["D"], original["M"], original[field]),
            f"Study 2 does not match its source observation: {row['source_id']}",
        )
    study2 = {}
    for provider in ("openai", "anthropic", "gemini"):
        study2[provider] = {}
        for phase in PHASES:
            planned = [row for row in extension if (row["provider"], row["phase"]) == (provider, phase)]
            valid = [row for row in planned if all(row[key] is not None for key in ("D", "B", "old_M", "new_M"))]
            expected = 149 if (provider, phase) == ("gemini", "after_followups") else 150
            reproduce.require(len(planned) == 150 and len(valid) == expected,
                              f"Unexpected Study 2 counts for {provider}/{phase}")
            study2[provider][phase] = {
                name: summarize_errors(valid, field)
                for name, field in (("old", "old_M"), ("new", "new_M"), ("baseline", "B"))
            }
    return {"study1": study1, "study2": study2}


def summarize_errors(rows, field):
    return world_summary([(row["world_id"], abs(row[field] - row["D"])) for row in rows], t975)


def study3_figures():
    case = reproduce.read("examples/study3_figure2_case.json")
    manifest = reproduce.read("registration/study3_manifest.json")
    validate_figure2_case(case, manifest, offline, evidence, worlds)
    for view, scores in zip("ABC", ([0, 6, 18, 24], [0, 6], [6]), strict=True):
        reproduce.require(case["views"][view]["possible_correct_counts"] == scores,
                          f"Unexpected score candidates for {view}")
    main = reproduce.run3(reproduce.read("data/study3.json"))["preregistered_main"]
    expected = reproduce.read("expected_sections.json")["study3"]["preregistered_main"]
    reproduce.require(reproduce.sha(main) == expected, "Study 3 main analysis checksum differs")
    primary = {row["metric"]: row for row in main["primary"]}
    reproduce.require(set(primary) == {"AE_Q50", "IS"} and
                      all(row["valid_pairs"] == 647 for row in primary.values()),
                      "Unexpected Study 3 co-primary metrics or pair counts")
    results = {
        "descriptive": {row["view"]: row for row in main["actual_by_view"]},
        "primary": primary,
        "B_to_C": {row["metric"]: row["estimate"]
                   for row in main["descriptive_B_minus_A_and_C_minus_B"]
                   if row["comparison"] == "C-B" and row["metric"] in primary},
    }
    return case, results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path, help="Output directory for PDFs and PNGs")
    cli.add_argument("--font-regular", type=Path, help="Path to the Times New Roman Regular font")
    cli.add_argument("--font-bold", type=Path, help="Path to the Times New Roman Bold font")
    args = cli.parse_args()
    fonts = {}
    for bold, path, filename in (
        (False, args.font_regular, "Times New Roman.ttf"),
        (True, args.font_bold, "Times New Roman Bold.ttf"),
    ):
        default = MAC_FONTS / filename
        if path is None and default.is_file():
            path = default
        fonts[bold] = register_font(path, bold=bold)
        print(f"Times New Roman {'Bold' if bold else 'Regular'}: {fonts[bold]}")

    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 9, "pdf.fonttype": 42,
                         "axes.spines.top": False, "axes.spines.right": False})
    figure1 = study1_and_2()
    figure2, figure3 = study3_figures()
    args.out.mkdir(parents=True, exist_ok=True)
    plot_one(figure1, args.out, fonts)
    plot_two(figure2, args.out, fonts)
    plot_three(figure3, args.out, fonts)


if __name__ == "__main__":
    main()
