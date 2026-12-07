"""Figure 10 -- speed-only generalisation and online-filter dropout (Phase 5).

Merges the two previous Phase-5 figures.  The old speed-generalisation figure
showed six near-identical bars at 1e-16 with no visible variation and no
dropout information; the old dropout figure had no error bars, no sample size
and no link to the paired test outcome.

(a) speed-only neighbour MAE and geometric anchor-recovery MAE across all 12
    target x direction x rule configurations;
(b) the 36 paired online-detector comparisons;
(c) neighbour dropout rate by detector, target and mixing rule;
(d) the target-level metrics that stay invariant while neighbours are dropped.

Sources: ``results/phase5_analysis/detector_summary.csv``, ``target_summary.csv``
and ``paired_detector_gain.csv``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from jengalab_figstyle import (
    AMBER,
    BLUE,
    DET_COLOR,
    DET_LABEL,
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
    PURPLE,
    REPO_ROOT,
    RULE_COLOR,
    TINT_GREY,
    VERMILLION,
    apply_style,
    blank_canvas,
    export,
    label,
    tidy,
)

W, H = 172.0, 120.0

AX_A = (16.0, 68.0, 66.0, 30.0)
AX_B = (98.0, 68.0, 68.0, 30.0)
AX_C = (16.0, 16.0, 66.0, 30.0)
AX_D = (98.0, 16.0, 68.0, 30.0)

DET_ORDER = ["speed", "stable5", "stable10", "plateau5"]
TARGETS = [51, 52, 53]
DIRECTION_COLOR = {"improvement": GREEN, "degradation": VERMILLION, "inconclusive": INK_MUTED}


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_generalisation(fig) -> None:
    """(a) speed-only MAE across the 12 confirmatory configurations."""
    ax = axes(fig, AX_A)
    detector = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "detector_summary.csv")
    target = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "target_summary.csv")

    configs = []
    for rule in ("geometric", "max"):
        for block in TARGETS:
            for direction in (-1, 1):
                configs.append((rule, block, direction))

    positions = np.arange(len(configs))
    neighbour = []
    anchor = []
    for rule, block, direction in configs:
        row = detector.loc[
            (detector["rule"] == rule)
            & (detector["target"] == block)
            & (detector["direction"] == direction)
            & (detector["detector"] == "speed")
        ]
        neighbour.append(float(row["mae"].iloc[0]))
        if rule == "geometric":
            row = target.loc[
                (target["rule"] == rule)
                & (target["target"] == block)
                & (target["direction"] == direction)
                & (target["detector"] == "speed")
            ]
            anchor.append(float(row["target_mae"].iloc[0]))
        else:
            anchor.append(np.nan)

    ax.plot(positions, neighbour, marker="o", markersize=3.4, linestyle="none", color=BLUE, zorder=4,
            label="neighbour temporal-max MAE")
    ax.plot(positions, anchor, marker="s", markersize=3.4, linestyle="none", color=GREEN, zorder=4,
            label="geometric anchor-recovery MAE")

    ax.set_yscale("log")
    ax.set_ylim(1e-18, 1e-14)
    ax.set_yticks([1e-18, 1e-17, 1e-16, 1e-15])
    ax.set_xticks(positions, [f"{block}\n{'+' if direction > 0 else '−'}" for _, block, direction in configs])
    ax.tick_params(axis="x", labelsize=4.8)
    ax.set_ylabel("MAE (log scale)", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")
    ax.legend(loc="lower left", fontsize=5.2, frameon=False, handlelength=1.0, labelspacing=0.2,
              borderaxespad=0.2)
    ax.axvline(5.5, color=HAIRLINE, linewidth=0.6, zorder=1)
    ax.annotate("geometric", xy=(2.5, 6e-15), fontsize=5.4, color=GREEN, ha="center", va="bottom", weight="bold")
    ax.annotate("max", xy=(8.5, 6e-15), fontsize=5.4, color=BLUE, ha="center", va="bottom", weight="bold")
    ax.set_xlabel("target block and extraction direction", fontsize=6.2, color=INK, labelpad=1.2)


def panel_paired(fig) -> None:
    """(b) the 36 paired online-detector comparisons."""
    ax = axes(fig, AX_B)
    paired = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "paired_detector_gain.csv")

    rng = np.random.default_rng(20261205)
    positions = {"stable5": 0, "stable10": 1, "plateau5": 2}
    for detector, position in positions.items():
        subset = paired.loc[paired["detector"] == detector]
        jitter = rng.uniform(-0.18, 0.18, size=len(subset))
        for offset, row in zip(jitter, subset.itertuples()):
            colour = DIRECTION_COLOR[str(row.comparison_direction)]
            ax.plot([position + offset], [float(row.mean_abs_error_difference)], marker="o",
                    markersize=3.0, linestyle="none", color=colour, zorder=4)
            ax.plot(
                [position + offset, position + offset],
                [float(row.ci_low), float(row.ci_high)],
                color=colour,
                linewidth=0.6,
                zorder=3,
            )

    ax.axhline(0.0, color=INK, linewidth=0.8, zorder=2)
    ax.set_xticks(list(positions.values()), [DET_LABEL[d] for d in positions])
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylabel("paired error difference\nversus slip speed", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")

    counts = paired["comparison_direction"].value_counts()
    ax.text(
        0.985,
        0.965,
        f"{int(counts.get('improvement', 0))} improvements\n"
        f"{int(counts.get('degradation', 0))} significant degradations\n"
        f"{int(counts.get('inconclusive', 0))} inconclusive",
        transform=ax.transAxes,
        fontsize=5.4,
        color=INK,
        ha="right",
        va="top",
        weight="bold",
    )
    ax.set_xlabel("causal online detector", fontsize=6.2, color=INK, labelpad=1.2)


def panel_dropout(fig) -> None:
    """(c) neighbour dropout rate by detector, target and mixing rule."""
    ax = axes(fig, AX_C)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "detector_summary.csv")

    groups = [(rule, block) for rule in ("geometric", "max") for block in TARGETS]
    positions = np.arange(len(groups))
    width = 0.20
    for index, detector in enumerate(DET_ORDER):
        values = []
        for rule, block in groups:
            subset = frame.loc[(frame["rule"] == rule) & (frame["target"] == block) & (frame["detector"] == detector)]
            values.append(float(subset["dropout_rate"].mean()) * 100.0)
        ax.bar(
            positions + (index - 1.5) * width,
            values,
            width=width * 0.92,
            color=DET_COLOR[detector],
            edgecolor=INK,
            linewidth=0.4,
            zorder=3,
        )

    ax.axvline(2.5, color=HAIRLINE, linewidth=0.6, zorder=1)
    ax.annotate("geometric", xy=(1.0, 30.5), fontsize=5.4, color=INK_MUTED, ha="center", va="bottom", weight="bold")
    ax.annotate("max", xy=(4.0, 30.5), fontsize=5.4, color=INK_MUTED, ha="center", va="bottom", weight="bold")
    ax.set_xticks(positions, [str(block) for _, block in groups])
    ax.tick_params(axis="x", labelsize=5.4)
    ax.set_ylim(0, 34)
    ax.set_yticks([0, 10, 20, 30])
    ax.set_xlabel("target block", fontsize=6.2, color=INK, labelpad=1.2)
    ax.set_ylabel("neighbour dropout rate (%)", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")


def panel_target_level(fig) -> None:
    """(d) target-level metrics that stay invariant while neighbours are dropped."""
    ax = axes(fig, AX_D)
    target = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "target_summary.csv")

    positions = np.arange(len(DET_ORDER))
    selected = []
    anchor_rate = []
    coverage = []
    for detector in DET_ORDER:
        subset = target.loc[target["detector"] == detector]
        selected.append(float(subset["mean_selected_neighbors"].mean()))
        anchor_rate.append(float(subset["anchor_selection_rate"].mean()))
        coverage.append(float(subset["coverage"].dropna().mean()))

    ax.bar(positions, selected, width=0.5, color=[DET_COLOR[d] for d in DET_ORDER],
           edgecolor=INK, linewidth=0.5, zorder=3)
    for x, value in zip(positions, selected):
        ax.annotate(f"{value:.2f}", xy=(x, value), xytext=(0, 2), textcoords="offset points",
                    fontsize=5.2, color=INK, ha="center", va="bottom")

    ax.set_xticks(positions, [DET_LABEL[d] for d in DET_ORDER])
    ax.tick_params(axis="x", labelsize=5.4)
    ax.set_ylim(0, 5.2)
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_ylabel("mean selected neighbours\nper probe", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")
    ax.text(
        0.985,
        0.965,
        f"anchor-selection rate {min(anchor_rate):.2f} in every detector\n"
        f"max-rule target coverage {min(coverage):.2f} in every detector",
        transform=ax.transAxes,
        fontsize=5.4,
        color=INK,
        ha="right",
        va="top",
        weight="bold",
    )


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    panel_generalisation(fig)
    panel_paired(fig)
    panel_dropout(fig)
    panel_target_level(fig)

    # detector key for panel (c)
    x = 16.0
    for detector in DET_ORDER:
        ax.add_patch(
            __import__("matplotlib").patches.Rectangle(
                (x, 50.2), 3.2, 2.6, facecolor=DET_COLOR[detector], edgecolor=INK, linewidth=0.4, zorder=3
            )
        )
        label(ax, x + 4.2, 51.5, DET_LABEL[detector], size=5.3, color=INK, ha="left")
        x += 7.0 + len(DET_LABEL[detector]) * 1.25

    for letter, x, y in (("a", 3.0, 112.0), ("b", 93.0, 112.0), ("c", 3.0, 56.0), ("d", 93.0, 56.0)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 112.0, "Speed-only generalisation", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 99.6, 112.0, "Online filters versus slip speed", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 56.0, "Neighbour dropout", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 99.6, 56.0, "Target level stays invariant", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        W / 2,
        4.4,
        "288 confirmatory probes, 12 target x direction x rule configurations, seeds 61004-61027; 442,101 contact points; "
        "0 safety violations and 0 collapses.\n"
        "Paired unit is the seed-level mean neighbour error, n = 24 pairs per comparison.  "
        "Every significant degradation occurs for target 52.",
        size=5.3,
        color=INK_MUTED,
    )

    return export(fig, "fig10_phase5_generalization_dropout")


if __name__ == "__main__":
    for path in build():
        print(path.name)
