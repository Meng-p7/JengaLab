"""Figure 9 -- the cone scalar and state synchronisation.

Replaces the previous two-panel, one-bar-each figure.  The scientific content of
manuscript section 5.3 is the correction of the tangential scalar and the
seed-44007 counterexample that the old figure did not show at all.

(a) the three candidate tangential scalars against the true friction in the
    controlled two-body cone experiment;
(b) the recorded seed-44007 contact quoted in the manuscript;
(c) the outcome of the initial 48-probe Jenga audit after the correction.

Sources: ``results/phase4_analysis/friction_cone_summary.csv``,
``results/phase4_contact_trace_audit.jsonl`` (seed 44007, max rule, block 52)
and ``results/phase4_analysis/contact_trace_summary.csv``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from jengalab_figstyle import (
    AMBER,
    BLUE,
    DATA_DIR,
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
    REPO_ROOT,
    TINT_BLUE,
    TINT_GREEN,
    VERMILLION,
    apply_style,
    blank_canvas,
    box,
    export,
    label,
    tidy,
)

W, H = 172.0, 104.0

AX_A = (16.0, 16.0, 68.0, 62.0)
AX_B = (100.0, 16.0, 28.0, 62.0)
AX_C1 = (140.0, 56.0, 27.0, 22.0)
AX_C2 = (140.0, 16.0, 27.0, 28.0)

SCALARS = [
    ("tangent_l1_ratio", "L1 ratio  (|t1|+|t2|)/n", BLUE, "o"),
    ("tangent_norm_ratio", "Euclidean norm", VERMILLION, "s"),
    ("tangent_max_component_ratio", "max component", AMBER, "^"),
]
CONES = [("pyramidal", GREEN), ("elliptic", BLUE)]


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_scalars(fig) -> None:
    """(a) the three candidate scalars against the true friction."""
    ax = axes(fig, AX_A)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "friction_cone_summary.csv")
    frame = frame.loc[frame["stage"] == "at_1mm"]

    groups = []
    for cone, _ in CONES:
        for angle in (0.0, 45.0, 90.0):
            groups.append((cone, angle))
    positions = np.arange(len(groups))
    offsets = [-0.24, 0.0, 0.24]

    for offset, (column, _, colour, marker) in zip(offsets, SCALARS):
        values = []
        for cone, angle in groups:
            row = frame.loc[(frame["cone"] == cone) & (frame["angle_deg"] == angle)]
            values.append(float(row[column].iloc[0]))
        ax.plot(
            positions + offset,
            values,
            marker=marker,
            markersize=4.0,
            linestyle="none",
            color=colour,
            zorder=4,
        )

    ax.axhline(0.5, color=INK, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=2)
    ax.text(0.988, 0.505, "true friction 0.50 ", transform=ax.get_yaxis_transform(),
            fontsize=5.4, color=INK, ha="right", va="bottom")

    ax.set_xticks(positions, [f"{angle:.0f}°" for _, angle in groups])
    ax.set_xlim(-0.6, len(groups) - 0.4)
    ax.set_ylim(0, 0.80)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75])
    ax.set_ylabel("tangential scalar", fontsize=6.6, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")

    # cone group labels and separators
    for index, (cone, colour) in enumerate(CONES):
        centre = index * 3 + 1
        ax.axvline(index * 3 - 0.5, color=HAIRLINE, linewidth=0.6, zorder=1)
        ax.annotate(
            f"{cone} cone",
            xy=(centre, 0.775),
            fontsize=6.0,
            color=colour,
            ha="center",
            va="top",
            weight="bold",
        )
    ax.set_xlabel("direction of the applied force in the contact tangent plane", fontsize=6.4, color=INK, labelpad=1.5)


def panel_counterexample(fig) -> None:
    """(b) the recorded seed-44007 contact."""
    ax = axes(fig, AX_B)
    frame = pd.read_csv(DATA_DIR / "fig09_seed44007_contact.csv")
    row = frame.iloc[0]
    expected = float(row["expected_mixed_friction"])
    l1 = float(row["tangent_l1_ratio"])
    l2 = float(row["tangent_norm_ratio"])

    entries = [
        ("theoretical mixed\nfriction", expected, INK, "reference"),
        ("pyramidal L1\nratio", l1, BLUE, "value"),
        ("Euclidean\nnorm", l2, VERMILLION, "value"),
    ]
    positions = np.arange(len(entries))[::-1]
    for position, (name, value, colour, kind) in zip(positions, entries):
        if kind == "reference":
            ax.barh([position], [value], height=0.46, color="none", edgecolor=INK,
                    linewidth=0.8, linestyle=(0, (3.0, 2.0)), zorder=3)
        else:
            ax.barh([position], [value], height=0.46, color=colour, edgecolor=INK,
                    linewidth=0.5, zorder=3)
        ax.annotate(
            f"{value:.4f}",
            xy=(value, position),
            xytext=(3, 0),
            textcoords="offset points",
            fontsize=5.6,
            color=colour,
            ha="left",
            va="center",
            weight="bold",
        )

    ax.set_yticks(positions, [name for name, _, _, _ in entries])
    ax.tick_params(axis="y", labelsize=5.2)
    ax.set_xlim(0, 0.92)
    ax.set_xticks([0.0, 0.25, 0.50, 0.75])
    ax.set_xlabel("value", fontsize=6.4, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="x")


def panel_outcome(fig) -> None:
    """(c) the initial 48-probe Jenga audit after the correction."""
    summary = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "contact_trace_summary.csv")

    ax = axes(fig, AX_C1)
    coverage = float(summary.loc[summary["method"] == "speed_upper_bound", "upper_bound_coverage"].iloc[0])
    ax.bar([0], [coverage], width=0.42, color=GREEN, edgecolor=INK, linewidth=0.5, zorder=3)
    ax.annotate(
        "24 / 24 seeds\nper mixing rule",
        xy=(0, coverage),
        xytext=(0, 3),
        textcoords="offset points",
        fontsize=5.2,
        color=INK,
        ha="center",
        va="bottom",
        weight="bold",
    )
    ax.set_xlim(-0.6, 0.6)
    ax.set_ylim(0, 1.42)
    ax.set_xticks([])
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_ylabel("max upper-bound\ncoverage", fontsize=6.0, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="y")

    ax = axes(fig, AX_C2)
    series = [
        ("anchor recovery", "mae", "o"),
        ("neighbour temporal max", "neighbor_max_mae", "s"),
    ]
    positions = np.arange(2)
    for offset, (name, column, marker) in zip((-0.16, 0.16), series):
        values = []
        for rule in ("geometric", "max"):
            row = summary.loc[summary["rule"] == rule]
            values.append(float(row[column].iloc[0]))
        ax.plot(positions + offset, values, marker=marker, markersize=4.2, linestyle="none",
                color=BLUE if marker == "o" else AMBER, zorder=4, label=name)
        for x, value in zip(positions + offset, values):
            ax.annotate(
                f"{value:.2e}",
                xy=(x, value),
                xytext=(0, 4),
                textcoords="offset points",
                fontsize=4.8,
                color=BLUE if marker == "o" else AMBER,
                ha="center",
                va="bottom",
            )
    ax.set_yscale("log")
    ax.set_ylim(1e-18, 1e-13)
    ax.set_yticks([1e-18, 1e-17, 1e-16, 1e-15])
    ax.set_xticks(positions, ["geometric", "max"])
    ax.tick_params(axis="x", labelsize=5.2)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylabel("MAE (log scale)", fontsize=6.0, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="y")
    ax.legend(loc="lower center", fontsize=4.8, frameon=False, handlelength=1.0,
              labelspacing=0.2, borderaxespad=0.1, ncol=1)


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    panel_scalars(fig)
    panel_counterexample(fig)
    panel_outcome(fig)

    # scalar key for panel (a)
    x = 16.0
    for column, text, colour, marker in SCALARS:
        ax.plot([x], [90.0], marker=marker, markersize=3.6, color=colour, zorder=4)
        label(ax, x + 2.4, 90.0, text, size=5.4, color=INK, ha="left")
        x += 6.0 + len(text) * 1.28

    for letter, x, y in (("a", 3.0, 97.0), ("b", 95.0, 97.0), ("c", 135.0, 97.0)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 97.0, "Which tangential scalar is the boundary?", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 101.6, 97.0, "Seed 44007", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 141.6, 97.0, "Corrected audit", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        W / 2,
        4.0,
        "(a) controlled two-body cone experiment, equal frictions 0.5, 1 mm snapshots, n = 3 per cell.\n"
        "(b) recorded contact of target block 51 with block 52 under max mixing.   "
        "(c) initial Jenga audit, 24 seeds per mixing rule (48 probe runs).",
        size=5.3,
        color=INK_MUTED,
    )

    return export(fig, "fig09_cone_scalar")


if __name__ == "__main__":
    for path in build():
        print(path.name)
