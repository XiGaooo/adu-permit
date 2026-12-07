"""Regenerate the charts in the research README from the aggregate results."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator


ROOT = Path(__file__).resolve().parent
INK = "#142b3b"
MUTED = "#526572"
GRID = "#e1e8ed"
YES = "#1a726c"
REVIEW = "#ce9730"
NO = "#a14647"
FALSE_YES = "#78538b"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "text.color": INK,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "savefig.facecolor": "white",
})


def heading(fig, title, subtitle):
    fig.text(0.04, 0.94, title, fontsize=17, fontweight="bold", va="top")
    fig.text(0.04, 0.855, subtitle, fontsize=10, color=MUTED, va="top")


def style_axis(ax):
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.tick_params(axis="both", length=0, pad=6)


def finish(fig, path, names, colors):
    handles = [Patch(facecolor=color, label=name) for name, color in zip(names, colors, strict=True)]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.045), ncols=len(handles),
               frameon=False, fontsize=10)
    fig.savefig(path, dpi=175)
    plt.close(fig)


def benchmark_figure(cohort, methods, title, subtitle, path):
    names = [label for _, label in methods]
    matrices = [cohort["confusions"][method] for method, _ in methods]
    yes_total, no_total = (cohort["reference"][label] for label in ("Yes", "No"))
    outcome_names = ("Automatic Yes", "Review", "Automatic No")
    positions = np.arange(len(names))
    fig, (adus, errors) = plt.subplots(ncols=2, figsize=(11.3, 3.4 + 0.28 * len(names)),
                                      gridspec_kw={"width_ratios": (2.55, 1)})
    fig.subplots_adjust(left=0.205, right=0.965, bottom=0.27, top=0.70, wspace=0.25)
    heading(fig, title, subtitle)
    start = np.zeros(len(names))
    for decision, color, ink in zip(("Yes", "Review", "No"), (YES, REVIEW, NO), ("white", INK, "white"),
                                    strict=True):
        counts = np.array([matrix[decision]["Yes"] for matrix in matrices])
        adus.barh(positions, counts, left=start, color=color, height=0.59)
        for i, count in enumerate(counts):
            if count >= max(1, yes_total * 0.045):
                adus.text(start[i] + count / 2, i, f"{count:,}", ha="center", va="center",
                          color=ink, fontweight="bold", fontsize=10)
        start += counts
    adus.set_xlim(0, yes_total)
    adus.set_yticks(positions, names)
    adus.set_title(f"Decisions on {yes_total:,} labeled ADUs", loc="left", fontweight="bold", pad=12)
    adus.set_xlabel("Permit count")
    adus.invert_yaxis()
    adus.get_yticklabels()[0].set_fontweight("bold")
    style_axis(adus)
    wrong_yes = [matrix["Yes"]["No"] for matrix in matrices]
    width = max(2, max(wrong_yes))
    errors.barh(positions, wrong_yes, color=FALSE_YES, height=0.48)
    for i, count in enumerate(wrong_yes):
        errors.text(count + width * 0.05, i, str(count), va="center", ha="left", fontweight="bold")
    errors.set_xlim(0, width * 1.31)
    errors.set_ylim(adus.get_ylim())
    errors.set_yticks([])
    errors.set_title("Incorrect Yes calls", loc="left", fontweight="bold", pad=12)
    errors.set_xlabel(f"Among {no_total:,} labeled non-ADUs")
    style_axis(errors)
    finish(fig, path, outcome_names, (YES, REVIEW, NO))


def historical_figure(history, path):
    methods = ("hybrid_ml", "title_aware_rules")
    names = ("Hybrid ML", "Title-aware rules")
    spot_checks = [history["spot_checks"][method] for method in methods]
    fig, axes = plt.subplots(ncols=2, figsize=(11.3, 4.0))
    fig.subplots_adjust(left=0.155, right=0.95, bottom=0.26, top=0.67, wspace=0.30)
    heading(fig, "2000 Southern California permit spot-checks",
            "Separate random samples from each method's Yes and No decisions, reviewed using permit text")
    positions = np.arange(len(methods))
    for ax, decision in zip(axes, ("Yes", "No"), strict=True):
        start = np.zeros(len(methods))
        for label, color, ink in zip(("Yes", "No", "Unsure"), (YES, NO, REVIEW),
                                     ("white", "white", INK), strict=True):
            counts = np.array([sample[decision][label] for sample in spot_checks])
            ax.barh(positions, counts, left=start, color=color, height=0.52)
            for i, count in enumerate(counts):
                if count >= 3:
                    ax.text(start[i] + count / 2, i, str(count), color=ink, fontsize=11, ha="center",
                            va="center", fontweight="bold")
                elif count:
                    ax.annotate(str(count), (start[i] + count, i), xytext=(4, 0),
                                textcoords="offset points", ha="left", va="center", fontsize=10)
            start += counts
        ax.set_xlim(0, max(start) * 1.09)
        ax.set_yticks(positions, names if decision == "Yes" else [])
        ax.set_xlabel("Reviewed permits")
        ax.set_title(f"Sample from automatic {decision} calls", loc="left", fontweight="bold", pad=14)
        ax.invert_yaxis()
        style_axis(ax)
    finish(fig, path, ("ADU", "Non-ADU", "Unclear from text"), (YES, NO, REVIEW))


def historical_release_figure(release, path):
    run = release["historical_full_run"]
    outside = release["outside_historical_benchmark"]["comparison_scenarios"]
    fig, (permits, units) = plt.subplots(ncols=2, figsize=(11.3, 4.1))
    fig.subplots_adjust(left=0.09, right=0.96, bottom=0.18, top=0.69, wspace=0.54)
    heading(fig, "Historical ADU results in context",
            "Year 2000 · Ten Southern California counties · Two ways of counting ADUs")

    counts = [run[version]["Yes"] for version in ("v1.5.0", "v1.6.0")]
    colors = ("#607b90", YES)
    permits.barh([0, 1], counts, color=colors, height=0.48)
    for i, count in enumerate(counts):
        permits.text(count + 10, i, f"{count:,}", va="center", color=colors[i], fontweight="bold")
    permits.set_title("Automatic Yes calls", loc="left", fontweight="bold", pad=13)
    permits.set_xlabel("Permit records in the 500,444-record rerun")
    permits.set_yticks([0, 1], ("v1.5", "v1.6"))

    estimates = [scenario["scaled_to_2000_housing_authorizations"] for scenario in outside]
    names = [f"{scenario['jurisdiction'].removeprefix('City of ')}\n{scenario['years']}"
             for scenario in outside]
    positions = np.arange(len(estimates))
    units.barh(positions, estimates, color="#425c80", height=0.43)
    for pos, count in zip(positions, estimates, strict=True):
        units.text(count + 10, pos, f"{count:,}", va="center", color="#425c80", fontweight="bold")
    units.set_title("Outside scenarios", loc="left", fontweight="bold", pad=13)
    units.set_xlabel("New ADU units suggested by later local rates")
    units.set_yticks(positions, names, fontsize=9)
    for axis in (permits, units):
        axis.set_xlim(0, 470)
        axis.invert_yaxis()
        style_axis(axis)
    fig.savefig(path, dpi=175)
    plt.close(fig)


def main():
    data = json.loads((ROOT / "benchmark_results.json").read_text(encoding="utf-8"))
    output = ROOT / "figures"
    output.mkdir(exist_ok=True)
    core = [
        ("context_rules_v1_6", "Python rules 1.6"),
        ("legacy_scope_rules_v1_5", "Python rules 1.5"),
        ("ml_four_fields", "ML with four fields"),
        ("hybrid_ml", "Hybrid ML"),
    ]
    benchmark_figure(
        data["september_2026"], [*core, ("ml_text_only", "Text-only ML"), ("description_only_rules", "Description-only rules")],
        "September replay · v1.6 found 452 labeled ADUs",
        "10,693 labeled test permits · Results reflect the final rule revisions",
        output / "september-holdout.png",
    )
    benchmark_figure(
        data["august_2026_pilot"], core,
        "August pilot · v1.6 found 16 of 20 labeled ADUs",
        "50 blinded labels · One ADU category used for refinement · Three Unsure labels outside these panels",
        output / "august-pilot.png",
    )
    if "southern_california_2000" in data:
        historical_figure(data["southern_california_2000"], output / "socal-2000-spot-checks.png")
    historical_release_figure(data["version_1_6"], output / "socal-2000-v16.png")


if __name__ == "__main__":
    main()
