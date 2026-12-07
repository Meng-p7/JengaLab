"""Figure 7 -- structural identifiability: graph structure, anchors and feasible sets.

Replaces the previous single-colour bar chart.  The final adversarial review
flagged (P3-2) that plotting ordinary MAE bars for structurally unidentifiable
cells invites the reader to treat a gauge choice as recovery evidence; panel (b)
therefore hatches and labels those cells explicitly.

Graph definitions are taken from ``scripts/phase4_graph_synthetic.py``; all
numbers come from ``results/phase4_analysis/graph_summary.csv``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from jengalab_figstyle import (
    AMBER,
    BLUE,
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
    REPO_ROOT,
    TINT_GREY,
    VERMILLION,
    apply_style,
    blank_canvas,
    export,
    label,
    line,
    tidy,
)

W, H = 172.0, 110.0

AX_B = (72.0, 58.0, 94.0, 32.0)
AX_C = (72.0, 17.0, 45.0, 24.0)
AX_D = (124.0, 17.0, 45.0, 24.0)

GRAPHS = {
    "chain": {"edges": [(1, 2), (2, 3), (3, 4)], "pos": {1: (0, 0), 2: (1, 0), 3: (2, 0), 4: (3, 0)},
              "class": "bipartite", "anchors": "1 anchor"},
    "star": {"edges": [(1, 2), (1, 3), (1, 4)], "pos": {1: (1.5, 1), 2: (0, 0), 3: (1.5, 0), 4: (3, 0)},
             "class": "bipartite", "anchors": "1 anchor"},
    "triangle": {"edges": [(1, 2), (2, 3), (1, 3)], "pos": {1: (0, 0), 2: (2, 0), 3: (1, 1.5)},
                 "class": "non-bipartite", "anchors": "no anchor"},
    "square_diagonal": {"edges": [(1, 2), (2, 3), (3, 4), (1, 4), (1, 3)],
                        "pos": {1: (0, 0), 2: (2, 0), 3: (2, 1.5), 4: (0, 1.5)},
                        "class": "non-bipartite", "anchors": "no anchor"},
    "disconnected": {"edges": [(1, 2), (3, 4)], "pos": {1: (0, 0), 2: (1.2, 0), 3: (2.2, 0), 4: (3.4, 0)},
                     "class": "two bipartite components", "anchors": "2 anchors"},
}
ORDER = ["chain", "star", "triangle", "square_diagonal", "disconnected"]
FULL = {
    "chain": "chain",
    "star": "star",
    "triangle": "triangle",
    "square_diagonal": "square +\ndiagonal",
    "disconnected": "disconnected",
}
SHORT = {
    "chain": "chain",
    "star": "star",
    "triangle": "triangle",
    "square_diagonal": "square+diag",
    "disconnected": "disconn.",
}


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def draw_gallery(ax) -> None:
    """Panel (a): the five graph families and their structural class."""
    row_h = 15.6
    for index, name in enumerate(ORDER):
        spec = GRAPHS[name]
        y = 90.0 - (index + 1) * row_h + 1.0
        bipartite = spec["class"] == "bipartite"
        colour = VERMILLION if bipartite else GREEN

        gx, gy = 8.0, y + 2.2
        sx, sy = 4.4, 3.2
        positions = {node: (gx + x * sx, gy + yy * sy) for node, (x, yy) in spec["pos"].items()}
        for left, right in spec["edges"]:
            line(ax, positions[left], positions[right], color=INK_MUTED, lw=0.8, zorder=3)
        for px, py in positions.values():
            ax.plot([px], [py], marker="o", markersize=4.2, color=colour, markeredgecolor=INK,
                    markeredgewidth=0.5, zorder=4)

        label(ax, 27.0, y + 6.6, FULL[name], size=6.0, weight="bold", color=INK, ha="left")
        label(ax, 27.0, y + 2.0, spec["class"], size=5.3, color=colour, ha="left")
        label(ax, 46.0, y + 4.4, spec["anchors"], size=5.3, color=INK_MUTED, ha="left")
        if index < len(ORDER) - 1:
            line(ax, (5.0, y - 1.4), (56.0, y - 1.4), color=HAIRLINE, lw=0.5)

    label(ax, 27.0, 94.0, "graph family", size=5.6, weight="bold", color=INK_MUTED, ha="left")
    label(ax, 46.0, 94.0, "anchors needed", size=5.6, weight="bold", color=INK_MUTED, ha="left")


def panel_geometric(fig) -> None:
    """Panel (b): geometric-mixing MAE, with unidentifiable cells marked as gauge."""
    ax = axes(fig, AX_B)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "graph_summary.csv")
    frame = frame.loc[(frame["rule"] == "geometric") & (frame["noise"] == 0.0)]

    width = 0.36
    positions = np.arange(len(ORDER))
    for offset, anchored, face in ((-width / 2, False, "#FFFFFF"), (width / 2, True, TINT_GREY)):
        values, identifiable = [], []
        for name in ORDER:
            row = frame.loc[(frame["graph"] == name) & (frame["anchored"] == anchored)]
            values.append(float(row["mae"].iloc[0]))
            identifiable.append(float(row["identifiable_rate"].iloc[0]) > 0.5)
        ax.bar(
            positions + offset,
            values,
            width=width * 0.92,
            color=[face if flag else "#FFFFFF" for flag in identifiable],
            edgecolor=INK,
            linewidth=0.5,
            zorder=3,
        )
        for x, value, flag in zip(positions + offset, values, identifiable):
            if not flag:
                ax.bar([x], [value], width=width * 0.92, color="none", edgecolor=VERMILLION,
                       linewidth=0.8, hatch="///", zorder=4)
                ax.annotate(
                    "gauge",
                    xy=(x, value),
                    xytext=(0, 2),
                    textcoords="offset points",
                    fontsize=5.0,
                    color=VERMILLION,
                    ha="center",
                    va="bottom",
                    weight="bold",
                )

    ax.set_yscale("log")
    ax.set_ylim(1e-18, 40.0)
    ax.set_xticks(positions, [SHORT[name] for name in ORDER])
    ax.tick_params(axis="x", labelsize=5.6)
    ax.set_ylabel("target friction MAE\n(log scale)", fontsize=6.6, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")


def panel_point_id(fig) -> None:
    """Panel (c): point-identification rate under maximum and minimum mixing."""
    ax = axes(fig, AX_C)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "graph_summary.csv")
    frame = frame.loc[frame["rule"].isin(["max", "min"])]

    width = 0.20
    positions = np.arange(len(ORDER))
    series = [
        ("max", False, BLUE, ""),
        ("max", True, BLUE, "///"),
        ("min", False, AMBER, ""),
        ("min", True, AMBER, "///"),
    ]
    for index, (rule, anchored, colour, hatch) in enumerate(series):
        values = []
        for name in ORDER:
            row = frame.loc[(frame["graph"] == name) & (frame["rule"] == rule) & (frame["anchored"] == anchored)]
            values.append(float(row["point_identification_rate"].iloc[0]))
        ax.bar(
            positions + (index - 1.5) * width,
            values,
            width=width * 0.92,
            color=colour if not hatch else "#FFFFFF",
            edgecolor=colour if hatch else INK,
            linewidth=0.5,
            hatch=hatch,
            zorder=3,
        )

    ax.axhline(1.0, color=INK, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=2)
    ax.text(0.015, 1.0, " full identification", transform=ax.get_yaxis_transform(),
            fontsize=5.2, color=INK, ha="left", va="bottom")
    ax.set_xticks(positions, [SHORT[name] for name in ORDER])
    ax.tick_params(axis="x", labelsize=5.0)
    for tick in ax.get_xticklabels():
        tick.set_rotation(35)
        tick.set_ha("right")
        tick.set_rotation_mode("anchor")
    ax.set_ylim(0, 1.22)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax.set_ylabel("point-identification rate", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")


def panel_width(fig) -> None:
    """Panel (d): feasible-set width under maximum mixing."""
    ax = axes(fig, AX_D)
    frame = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "graph_summary.csv")
    frame = frame.loc[frame["rule"] == "max"]

    width = 0.36
    positions = np.arange(len(ORDER))
    for offset, anchored, hatch in ((-width / 2, False, ""), (width / 2, True, "///")):
        values = []
        for name in ORDER:
            row = frame.loc[(frame["graph"] == name) & (frame["anchored"] == anchored)]
            values.append(float(row["mean_bound_width"].iloc[0]))
        ax.bar(
            positions + offset,
            values,
            width=width * 0.92,
            color="#FFFFFF" if hatch else BLUE,
            edgecolor=INK,
            linewidth=0.5,
            hatch=hatch,
            zorder=3,
        )

    ax.set_xticks(positions, [SHORT[name] for name in ORDER])
    ax.tick_params(axis="x", labelsize=5.0)
    for tick in ax.get_xticklabels():
        tick.set_rotation(35)
        tick.set_ha("right")
        tick.set_rotation_mode("anchor")
    ax.set_ylim(0, 0.80)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax.set_ylabel("mean feasible-set width", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    draw_gallery(ax)
    panel_geometric(fig)
    panel_point_id(fig)
    panel_width(fig)

    for letter, x, y in (("a", 3.0, 102.5), ("b", 67.0, 102.5), ("c", 67.0, 51.5), ("d", 119.0, 51.5)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 102.5, "Graph families", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 73.6, 102.5, "Geometric mixing, exact observations", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 73.6, 98.4, "white = no anchor,   grey = one anchor at node 1", size=5.4, color=INK_MUTED, ha="left")
    label(
        ax,
        73.6,
        94.6,
        "hatched red = not structurally identifiable, so the MAE is a gauge choice, not recovery",
        size=5.4,
        color=INK_MUTED,
        ha="left",
    )
    label(ax, 73.6, 51.5, "Max / min mixing: point identification", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 125.6, 51.5, "Feasible-set width", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 73.6, 47.6, "blue = max, amber = min; hatched = anchored", size=5.2, color=INK_MUTED, ha="left")
    label(ax, 125.6, 47.6, "max mixing; min mixing is unbounded", size=5.2, color=INK_MUTED, ha="left")

    label(
        ax,
        W / 2,
        4.0,
        "All cells: exact observations, n = 3 seeds, positive frictions.   "
        "Bound coverage is 1.0 in every maximum and minimum cell.",
        size=5.3,
        color=INK_MUTED,
    )

    return export(fig, "fig07_graph_identifiability")


if __name__ == "__main__":
    for path in build():
        print(path.name)
