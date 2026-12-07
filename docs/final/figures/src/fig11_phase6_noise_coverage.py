"""Figure 11 -- noise and dropout expose a bias-coverage tradeoff (Phase 6).

Replaces the two previous Phase-6 figures.  The old error figure used a linear
y axis that made the zero-noise condition unreadable and carried no uncertainty
or sample size; the old coverage figure had fifteen legend entries with repeated
colours across dropout levels and a legend that overlapped the data.

(a) mean neighbour absolute error against force-noise CV, one panel per dropout
    level, log y axis;
(b) max-rule target coverage against force-noise CV with the preregistered 95 %
    criterion drawn and labelled;
(c) the tradeoff itself at 10 % force noise;
(d) Holm-corrected paired outcomes, separating the nine zero-noise numerical
    differences from the 27 nonzero-noise improvements.

Sources: ``results/phase6_analysis/condition_summary.csv`` and
``paired_seed_tests.csv``.  288 confirmatory probes, 50 noise replicates per
condition, 24 seed pairs per comparison.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from jengalab_figstyle import (
    AGG_COLOR,
    AGG_LABEL,
    AGG_MARKER,
    AGG_STYLE,
    AMBER,
    BLUE,
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
    PURPLE,
    REPO_ROOT,
    TINT_GREY,
    VERMILLION,
    apply_style,
    blank_canvas,
    export,
    label,
    tidy,
)

W, H = 172.0, 122.0

AX_A = [(16.0, 70.0, 44.0, 28.0), (64.0, 70.0, 44.0, 28.0), (112.0, 70.0, 44.0, 28.0)]
AX_B = (16.0, 16.0, 66.0, 32.0)
AX_C = (100.0, 16.0, 30.0, 32.0)
AX_D = (144.0, 16.0, 24.0, 32.0)

AGG_ORDER = ["max", "q95", "top3_mean", "top5_median", "stable5_max"]
DROPOUTS = [0.0, 0.05, 0.10]


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_error(fig, frame) -> None:
    """(a) neighbour error against force noise, one panel per dropout level."""
    for index, dropout in enumerate(DROPOUTS):
        ax = axes(fig, AX_A[index])
        subset = frame.loc[frame["dropout_rate"] == dropout]
        for aggregator in AGG_ORDER:
            rows = subset.loc[subset["aggregator"] == aggregator].sort_values("force_cv")
            ax.plot(
                rows["force_cv"] * 100.0,
                rows["mean_neighbor_abs_error"],
                color=AGG_COLOR[aggregator],
                linestyle=AGG_STYLE[aggregator],
                marker=AGG_MARKER[aggregator],
                markersize=3.0,
                linewidth=1.1,
                zorder=4,
            )
        ax.set_yscale("log")
        ax.set_ylim(1e-18, 4.0)
        ax.set_xlim(-0.6, 10.6)
        ax.set_xticks([0, 1, 5, 10])
        ax.set_yticks([1e-18, 1e-12, 1e-6, 1e0])
        if index == 0:
            ax.set_ylabel("mean neighbour absolute error\n(log scale)", fontsize=6.4, color=INK, labelpad=2.0)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("force-noise CV (%)", fontsize=6.2, color=INK, labelpad=1.2)
        tidy(ax, grid_axis="y")
        ax.text(
            0.985,
            0.035,
            f"dropout {dropout * 100:.0f} %",
            transform=ax.transAxes,
            fontsize=5.6,
            color=INK,
            ha="right",
            va="bottom",
            weight="bold",
        )


def panel_coverage(fig, frame) -> None:
    """(b) max-rule target coverage against force noise."""
    ax = axes(fig, AX_B)
    for aggregator in AGG_ORDER:
        rows = frame.loc[frame["aggregator"] == aggregator].groupby("force_cv", as_index=False)["coverage"].mean()
        rows = rows.sort_values("force_cv")
        ax.plot(
            rows["force_cv"] * 100.0,
            rows["coverage"],
            color=AGG_COLOR[aggregator],
            linestyle=AGG_STYLE[aggregator],
            marker=AGG_MARKER[aggregator],
            markersize=3.2,
            linewidth=1.1,
            zorder=4,
        )

    ax.axhline(0.95, color=INK, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=2)
    ax.text(0.985, 0.955, "preregistered 95 % criterion ", transform=ax.get_yaxis_transform(),
            fontsize=5.4, color=INK, ha="right", va="bottom")

    ax.set_xlim(-0.6, 10.6)
    ax.set_ylim(0, 1.12)
    ax.set_xticks([0, 1, 5, 10])
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax.set_xlabel("force-noise CV (%)", fontsize=6.2, color=INK, labelpad=1.2)
    ax.set_ylabel("max-rule target coverage", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")
    ax.text(
        0.015,
        0.035,
        "mean over the three dropout levels",
        transform=ax.transAxes,
        fontsize=5.3,
        color=INK_MUTED,
        ha="left",
        va="bottom",
    )


def panel_tradeoff(fig, frame) -> None:
    """(c) the bias-coverage tradeoff at 10 % force noise."""
    ax = axes(fig, AX_C)
    subset = frame.loc[(frame["force_cv"] == 0.10) & (frame["dropout_rate"] == 0.0)]
    label_offsets = {
        "max": (5, 3, "left", "bottom"),
        "q95": (5, -1, "left", "center"),
        "top3_mean": (-5, 3, "right", "bottom"),
        "top5_median": (-5, -2, "right", "top"),
        "stable5_max": (5, -1, "left", "center"),
    }
    for aggregator in AGG_ORDER:
        row = subset.loc[subset["aggregator"] == aggregator]
        if row.empty:
            continue
        error = float(row["mean_neighbor_abs_error"].iloc[0])
        coverage = float(row["coverage"].iloc[0])
        ax.plot([coverage], [error], marker=AGG_MARKER[aggregator], markersize=5.0,
                color=AGG_COLOR[aggregator], zorder=5)
        dx, dy, ha, va = label_offsets[aggregator]
        ax.annotate(
            AGG_LABEL[aggregator],
            xy=(coverage, error),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=5.0,
            color=AGG_COLOR[aggregator],
            ha=ha,
            va=va,
        )

    ax.axvline(0.95, color=INK, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=2)
    ax.set_xlim(0.0, 1.08)
    ax.set_ylim(0, 1.15)
    ax.set_xticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax.set_xlabel("max-rule target coverage", fontsize=6.2, color=INK, labelpad=1.2)
    ax.set_ylabel("mean neighbour error", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="both")
    ax.text(
        0.30,
        0.55,
        "10 % force noise,\nno dropout",
        transform=ax.transAxes,
        fontsize=5.3,
        color=INK,
        ha="left",
        va="center",
        weight="bold",
    )


def panel_outcomes(fig) -> None:
    """(d) Holm-corrected paired outcomes by aggregator."""
    ax = axes(fig, AX_D)
    paired = pd.read_csv(REPO_ROOT / "results" / "phase6_analysis" / "paired_seed_tests.csv")

    records = []
    for aggregator in AGG_ORDER:
        subset = paired.loc[paired["aggregator"] == aggregator]
        zero = subset.loc[(subset["force_cv"] == 0.0) & (subset["comparison_direction"] == "improvement")]
        nonzero = subset.loc[(subset["force_cv"] > 0.0) & (subset["comparison_direction"] == "improvement")]
        degradation = subset.loc[subset["comparison_direction"] == "degradation"]
        records.append(
            {
                "aggregator": aggregator,
                "zero": len(zero),
                "nonzero": len(nonzero),
                "degradation": len(degradation),
            }
        )
    table = pd.DataFrame(records)

    positions = np.arange(len(AGG_ORDER))
    ax.bar(positions, table["nonzero"], width=0.6, color=GREEN, edgecolor=INK, linewidth=0.4, zorder=3)
    ax.bar(positions, table["zero"], width=0.6, bottom=table["nonzero"], color=TINT_GREY,
           edgecolor=INK, linewidth=0.4, hatch="///", zorder=3)
    ax.bar(positions, -table["degradation"], width=0.6, color=VERMILLION, edgecolor=INK,
           linewidth=0.4, zorder=3)

    ax.axhline(0.0, color=INK, linewidth=0.8, zorder=2)
    ax.set_xticks(positions, ["max", "q95", "top-3", "top-5", "stable5"])
    ax.tick_params(axis="x", labelsize=4.8)
    ax.set_ylim(-18, 14)
    ax.set_yticks([-12, -6, 0, 6, 12])
    ax.set_ylabel("number of comparisons", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")
    ax.text(
        0.015,
        0.035,
        "above 0: improvement\nbelow 0: degradation",
        transform=ax.transAxes,
        fontsize=4.9,
        color=INK,
        ha="left",
        va="bottom",
        linespacing=1.5,
    )


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    frame = pd.read_csv(REPO_ROOT / "results" / "phase6_analysis" / "condition_summary.csv")
    frame = frame.loc[frame["split"] == "confirmatory"]

    panel_error(fig, frame)
    panel_coverage(fig, frame)
    panel_tradeoff(fig, frame)
    panel_outcomes(fig)

    # aggregator key
    x = 16.0
    for aggregator in AGG_ORDER:
        ax.plot([x], [103.0], marker=AGG_MARKER[aggregator], markersize=3.4, color=AGG_COLOR[aggregator], zorder=4)
        ax.plot([x + 1.6, x + 5.2], [103.0, 103.0], color=AGG_COLOR[aggregator],
                linewidth=1.1, linestyle=AGG_STYLE[aggregator], zorder=4)
        label(ax, x + 6.2, 103.0, AGG_LABEL[aggregator], size=5.4, color=INK, ha="left")
        x += 8.0 + len(AGG_LABEL[aggregator]) * 1.28

    for letter, x, y in (("a", 3.0, 113.0), ("b", 3.0, 57.0), ("c", 94.0, 57.0), ("d", 138.0, 57.0)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 113.0, "Neighbour error under force noise and contact dropout", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 57.0, "Coverage against the preregistered criterion", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 100.6, 57.0, "Bias-coverage tradeoff", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 144.6, 57.0, "Paired outcomes", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        W / 2,
        4.4,
        "288 confirmatory probes (seeds 62001-62024), 12 force-noise x contact-dropout conditions, 50 noise replicates per condition.\n"
        "Paired unit is the seed mean across configurations, n = 24 pairs.  48 Holm comparisons: 27 improvements under nonzero "
        "force noise, 9 zero-noise numerical differences (hatched in (d)), 12 degradations.",
        size=5.3,
        color=INK_MUTED,
    )

    return export(fig, "fig11_phase6_noise_coverage")


if __name__ == "__main__":
    for path in build():
        print(path.name)
