"""Figure 3 -- how contact state, observation noise and contact dropout change what a probe reports.

All four panels use recorded results; nothing is simulated or synthesised here.

(a) contact state -- across the 48 recorded Phase-4 probes, the fraction of
    target contacts whose pyramidal L1 ratio never reaches the cone boundary.
(b) observation noise -- Phase-6 confirmatory mean neighbour absolute error
    against force-noise coefficient of variation, no contact dropout.
(c) contact dropout -- Phase-5 confirmatory neighbour dropout rate by causal
    online detector and target block.
(d) the divergence -- neighbour dropout against target-level max-rule coverage
    loss for the same detectors.

The full results appear in Figures 10 and 11; this figure is the intuition.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from jengalab_figstyle import (
    AGG_COLOR,
    AGG_LABEL,
    AGG_MARKER,
    AGG_STYLE,
    DATA_DIR,
    DET_COLOR,
    DET_LABEL,
    HAIRLINE,
    INK,
    INK_MUTED,
    REPO_ROOT,
    RULE_COLOR,
    apply_style,
    blank_canvas,
    export,
    label,
    tidy,
)

W, H = 172.0, 114.0

# axes rectangles in millimetres: (left, bottom, width, height)
AX_A = (13.0, 66.0, 68.0, 34.0)
AX_B = (100.0, 66.0, 66.0, 34.0)
AX_C = (13.0, 16.0, 68.0, 32.0)
AX_D = (100.0, 16.0, 66.0, 32.0)

AGG_ORDER = ["max", "q95", "top3_mean", "top5_median", "stable5_max"]
DET_ORDER = ["speed", "stable5", "stable10", "plateau5"]
TARGETS = [51, 52, 53]


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_state(fig) -> None:
    """(a) fraction of target contacts that never reach the cone boundary."""
    ax = axes(fig, AX_A)
    census = pd.read_csv(DATA_DIR / "fig05_contact_census.csv")
    census["frac_below"] = census["n_below_boundary"] / census["n_contacts"]

    rng = np.random.default_rng(20261205)
    for index, rule in enumerate(("max", "geometric")):
        values = census.loc[census["rule"] == rule, "frac_below"].to_numpy() * 100.0
        jitter = rng.uniform(-0.16, 0.16, size=values.size)
        ax.plot(
            np.full(values.size, index) + jitter,
            values,
            marker="o",
            markersize=2.6,
            linestyle="none",
            color=RULE_COLOR[rule],
            alpha=0.75,
            zorder=3,
        )
        mean = float(values.mean())
        ax.plot([index - 0.28, index + 0.28], [mean, mean], color=INK, linewidth=1.3, zorder=5)
        ax.annotate(
            f"mean {mean:.1f}%",
            xy=(index + 0.28, mean),
            xytext=(4, 0),
            textcoords="offset points",
            fontsize=5.6,
            color=INK,
            ha="left",
            va="center",
        )

    ax.set_xticks([0, 1], ["max", "geometric"])
    ax.set_xlim(-0.55, 1.75)
    ax.set_ylim(0, 60)
    ax.set_ylabel("contacts never reaching\nthe cone boundary (%)", fontsize=6.6, color=INK, labelpad=2.0)
    ax.set_xlabel("mixing rule", fontsize=6.6, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="y")
    ax.text(
        0.015,
        0.965,
        "one point per probe, n = 24 per rule",
        transform=ax.transAxes,
        fontsize=5.5,
        color=INK_MUTED,
        ha="left",
        va="top",
    )


def panel_noise(fig) -> None:
    """(b) neighbour error against force-noise coefficient of variation."""
    ax = axes(fig, AX_B)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase6_analysis" / "condition_summary.csv")
    frame = frame.loc[(frame["split"] == "confirmatory") & (frame["dropout_rate"] == 0.0)]

    for aggregator in AGG_ORDER:
        subset = frame.loc[frame["aggregator"] == aggregator].sort_values("force_cv")
        ax.plot(
            subset["force_cv"] * 100.0,
            subset["mean_neighbor_abs_error"],
            color=AGG_COLOR[aggregator],
            linestyle=AGG_STYLE[aggregator],
            marker=AGG_MARKER[aggregator],
            markersize=3.2,
            linewidth=1.2,
            zorder=4,
            label=AGG_LABEL[aggregator],
        )

    ax.set_yscale("log")
    ax.set_ylim(1e-18, 4.0)
    ax.set_xlim(-0.6, 10.6)
    ax.set_xticks([0, 1, 5, 10])
    ax.set_xlabel("force-noise CV (%)", fontsize=6.6, color=INK, labelpad=1.5)
    ax.set_ylabel("mean neighbour absolute error\n(log scale)", fontsize=6.6, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")
    ax.legend(
        loc="lower right",
        bbox_to_anchor=(0.995, 0.045),
        fontsize=5.5,
        frameon=False,
        handlelength=1.8,
        labelspacing=0.28,
        borderaxespad=0.1,
    )
    ax.text(
        0.015,
        0.035,
        "at 0 % noise the order statistics sit at\nmachine precision (about 1e-17)",
        transform=ax.transAxes,
        fontsize=5.4,
        color=INK_MUTED,
        ha="left",
        va="bottom",
    )


def panel_dropout(fig) -> None:
    """(c) neighbour dropout rate by detector and target block."""
    ax = axes(fig, AX_C)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "detector_summary.csv")
    frame = frame.loc[frame["rule"] == "geometric"]

    width = 0.20
    positions = np.arange(len(TARGETS))
    for index, detector in enumerate(DET_ORDER):
        values = []
        for target in TARGETS:
            subset = frame.loc[(frame["detector"] == detector) & (frame["target"] == target)]
            values.append(float(subset["dropout_rate"].mean()) * 100.0)
        ax.bar(
            positions + (index - 1.5) * width,
            values,
            width=width * 0.92,
            color=DET_COLOR[detector],
            edgecolor=INK,
            linewidth=0.4,
            zorder=3,
            label=DET_LABEL[detector],
        )

    ax.set_xticks(positions, [str(target) for target in TARGETS])
    ax.set_xlabel("target block", fontsize=6.6, color=INK, labelpad=1.5)
    ax.set_ylabel("neighbour dropout rate (%)", fontsize=6.6, color=INK, labelpad=2.0)
    ax.set_ylim(0, 36)
    tidy(ax, grid_axis="y")
    ax.legend(
        loc="upper left",
        fontsize=5.5,
        frameon=False,
        handlelength=1.2,
        labelspacing=0.25,
        ncol=2,
        borderaxespad=0.1,
    )
    ax.text(
        0.985,
        0.965,
        "mean over both directions, geometric rule",
        transform=ax.transAxes,
        fontsize=5.4,
        color=INK_MUTED,
        ha="right",
        va="top",
    )


def panel_divergence(fig) -> None:
    """(d) neighbour dropout against target-level coverage loss."""
    ax = axes(fig, AX_D)
    detector_summary = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "detector_summary.csv")
    target_summary = pd.read_csv(REPO_ROOT / "results" / "phase5_analysis" / "target_summary.csv")

    dropout = []
    coverage_loss = []
    for detector in DET_ORDER:
        dropout.append(float(detector_summary.loc[detector_summary["detector"] == detector, "dropout_rate"].mean()) * 100.0)
        subset = target_summary.loc[target_summary["detector"] == detector, "coverage"].dropna()
        coverage_loss.append((1.0 - float(subset.mean())) * 100.0)

    positions = np.arange(len(DET_ORDER))
    width = 0.34
    ax.bar(
        positions - width / 2,
        dropout,
        width=width * 0.94,
        color=[DET_COLOR[d] for d in DET_ORDER],
        edgecolor=INK,
        linewidth=0.4,
        zorder=3,
        label="neighbour dropout rate",
    )
    ax.bar(
        positions + width / 2,
        coverage_loss,
        width=width * 0.94,
        color="#FFFFFF",
        edgecolor=INK,
        linewidth=0.4,
        hatch="///",
        zorder=3,
        label="target-level max-rule coverage loss",
    )
    for x, value in zip(positions + width / 2, coverage_loss):
        ax.annotate(
            "0.0",
            xy=(x, 0.4),
            fontsize=5.4,
            color=INK,
            ha="center",
            va="bottom",
        )

    ax.set_xticks(positions, [DET_LABEL[d] for d in DET_ORDER])
    ax.set_xlabel("causal online detector", fontsize=6.6, color=INK, labelpad=1.5)
    ax.set_ylabel("rate (%)", fontsize=6.6, color=INK, labelpad=2.0)
    ax.set_ylim(0, 36)
    tidy(ax, grid_axis="y")
    ax.legend(
        loc="upper left",
        fontsize=5.5,
        frameon=False,
        handlelength=1.2,
        labelspacing=0.25,
        borderaxespad=0.1,
    )
    ax.text(
        0.985,
        0.80,
        "target-level redundancy hides\nevery neighbour-level loss",
        transform=ax.transAxes,
        fontsize=5.5,
        color=INK,
        ha="right",
        va="center",
        weight="bold",
    )


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    panel_state(fig)
    panel_noise(fig)
    panel_dropout(fig)
    panel_divergence(fig)

    for letter, x, y in (("a", 3.0, 107.5), ("b", 90.0, 107.5), ("c", 3.0, 55.0), ("d", 90.0, 55.0)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 107.5, "Contact state", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 96.6, 107.5, "Observation noise", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 55.0, "Contact dropout", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 96.6, 55.0, "Measurement level versus target level", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        W / 2,
        3.0,
        "(a), (c), (d): recorded Phase-4 and Phase-5 probes.   "
        "(b): Phase-6 confirmatory set, 288 probes, 50 noise replicates per condition, no contact dropout.",
        size=5.6,
        color=INK_MUTED,
    )

    return export(fig, "fig03_measurement_regimes")


if __name__ == "__main__":
    for path in build():
        print(path.name)
