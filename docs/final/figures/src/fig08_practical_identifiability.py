"""Figure 8 -- practical identifiability: recovery is conditional on structure and model.

Section 5.2 reports the 29 improvement / 2 degradation / 1 inconclusive outcome
over 32 graph-condition cells in prose only.  This figure shows which cells they
are and why the two degradations happen.

(a) all 32 paired comparisons (graph least squares minus aggregate
    max-incident MAE), 95 % CI, grouped by graph family, with recovery-eligible
    and non-eligible cells distinguished.
(b) per-family MAE of the three estimators across the eight conditions.

Sources: ``results/phase4_analysis/practical_identifiability_paired.csv`` and
``practical_identifiability_summary.csv``.  200 seeds per cell.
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

W, H = 172.0, 112.0

AX_A = (34.0, 17.0, 40.0, 75.0)

FAMILIES = ["chain", "star", "triangle", "square_diagonal"]
FAMILY_LABEL = {
    "chain": "chain",
    "star": "star",
    "triangle": "triangle",
    "square_diagonal": "square + diagonal",
}
CONDITIONS = [
    "exact",
    "ratio_noise_1pct",
    "ratio_noise_5pct",
    "ratio_noise_10pct",
    "anchor_noise_1pct",
    "anchor_noise_5pct",
    "missing_edge",
    "wrong_rule",
]
CONDITION_LABEL = {
    "exact": "exact",
    "ratio_noise_1pct": "ratio noise 1 %",
    "ratio_noise_5pct": "ratio noise 5 %",
    "ratio_noise_10pct": "ratio noise 10 %",
    "anchor_noise_1pct": "anchor noise 1 %",
    "anchor_noise_5pct": "anchor noise 5 %",
    "missing_edge": "missing edge",
    "wrong_rule": "wrong rule",
}
METHOD_COLOR = {"prior": INK_MUTED, "aggregate_max_incident": AMBER, "graph_ls": BLUE}
METHOD_LABEL = {
    "prior": "prior only",
    "aggregate_max_incident": "aggregate max-incident",
    "graph_ls": "graph least squares",
}
METHOD_MARKER = {"prior": "s", "aggregate_max_incident": "^", "graph_ls": "o"}


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_forest(fig) -> None:
    ax = axes(fig, AX_A)
    paired = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "practical_identifiability_paired.csv")

    rows = []
    for family in FAMILIES:
        for condition in CONDITIONS:
            match = paired.loc[(paired["graph"] == family) & (paired["condition"] == condition)]
            if match.empty:
                continue
            record = match.iloc[0]
            rows.append(
                {
                    "family": family,
                    "condition": condition,
                    "mean": float(record["mean_mae_difference"]),
                    "low": float(record["ci_low"]),
                    "high": float(record["ci_high"]),
                    "eligible": bool(record["recovery_eligible"]),
                    "direction": str(record["direction"]),
                }
            )
    table = pd.DataFrame(rows)

    ax.axvline(0.0, color=INK, linewidth=0.8, zorder=2)
    positions = np.arange(len(table))[::-1]

    for position, row in zip(positions, table.itertuples()):
        colour = GREEN if row.eligible else VERMILLION
        ax.plot([row.low, row.high], [position, position], color=colour, linewidth=1.0, zorder=4)
        ax.plot([row.mean], [position], marker="o", markersize=2.6, color=colour, zorder=5)

    # family separators
    for boundary in range(1, len(FAMILIES)):
        index = boundary * len(CONDITIONS)
        ax.axhline(len(table) - index - 0.5, color=HAIRLINE, linewidth=0.6, zorder=1)

    ax.set_yticks(positions, [CONDITION_LABEL[c] for c in table["condition"]])
    ax.tick_params(axis="y", labelsize=5.0)
    ax.set_xlim(-0.16, 0.03)
    ax.set_xticks([-0.15, -0.10, -0.05, 0.0])
    ax.set_xlabel("paired MAE difference", fontsize=6.4, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="x")

    # family labels on the canvas, aligned to each block
    block_height = AX_A[3] / len(table)
    for index, family in enumerate(FAMILIES):
        centre = AX_A[1] + AX_A[3] - (index + 0.5) * len(CONDITIONS) * block_height
        label(
            __import__("matplotlib").pyplot.gcf().axes[0],
            3.0,
            centre,
            FAMILY_LABEL[family],
            size=6.0,
            weight="bold",
            color=INK,
            ha="left",
            va="center",
        )


def panel_methods(fig) -> None:
    """Four small panels: MAE of the three estimators across the eight conditions."""
    summary = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "practical_identifiability_summary.csv")

    panel_w, panel_h = 43.0, 29.0
    origins = [(78.0, 58.0), (124.0, 58.0), (78.0, 16.0), (124.0, 16.0)]
    for index, family in enumerate(FAMILIES):
        left, bottom = origins[index]
        ax = axes(fig, (left, bottom, panel_w, panel_h))
        subset = summary.loc[summary["graph"] == family]
        x = np.arange(len(CONDITIONS))
        for method in ("prior", "aggregate_max_incident", "graph_ls"):
            values = []
            for condition in CONDITIONS:
                row = subset.loc[(subset["condition"] == condition) & (subset["method"] == method)]
                values.append(float(row["mae"].iloc[0]) if not row.empty else np.nan)
            ax.plot(
                x,
                values,
                color=METHOD_COLOR[method],
                marker=METHOD_MARKER[method],
                markersize=2.8,
                linewidth=1.0,
                zorder=4,
            )
        ax.set_yscale("log")
        ax.set_ylim(1e-17, 1.0)
        ax.set_xlim(-0.5, len(CONDITIONS) - 0.5)
        ax.set_xticks(x, [CONDITION_LABEL[c].replace(" noise ", " ").replace("ratio ", "r").replace("anchor ", "a") for c in CONDITIONS])
        ax.tick_params(axis="x", labelsize=4.6)
        for tick in ax.get_xticklabels():
            tick.set_rotation(45)
            tick.set_ha("right")
            tick.set_rotation_mode("anchor")
        ax.set_yticks([1e-16, 1e-12, 1e-8, 1e-4, 1e0])
        ax.tick_params(axis="y", labelsize=5.0)
        if index % 2 == 0:
            ax.set_ylabel("target friction MAE", fontsize=6.0, color=INK, labelpad=1.5)
        tidy(ax, grid_axis="y")
        label(
            __import__("matplotlib").pyplot.gcf().axes[0],
            left,
            bottom + panel_h + 2.2,
            FAMILY_LABEL[family],
            size=6.0,
            weight="bold",
            color=INK,
            ha="left",
        )


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    panel_forest(fig)
    panel_methods(fig)

    for letter, x, y in (("a", 3.0, 104.0), ("b", 74.0, 104.0)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 104.0, "All 32 paired comparisons", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 80.6, 104.0, "Estimator MAE by condition and family", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        9.6,
        99.6,
        "graph least squares minus aggregate max-incident MAE.\n"
        "green = recovery-eligible (structurally identifiable and correctly\nspecified);  red = not eligible.  Negative values favour graph LS.",
        size=5.4,
        color=INK_MUTED,
        ha="left",
    )
    label(
        ax,
        80.6,
        99.6,
        "200 seeds per cell.  A wrong mixing rule degrades chain and star but not the cyclic graphs.",
        size=5.4,
        color=INK_MUTED,
        ha="left",
    )

    # method key for panel (b)
    x = 80.6
    for method in ("prior", "aggregate_max_incident", "graph_ls"):
        ax.plot([x], [94.0], marker=METHOD_MARKER[method], markersize=3.0, color=METHOD_COLOR[method], zorder=4)
        ax.plot([x + 1.6, x + 5.0], [94.0, 94.0], color=METHOD_COLOR[method], linewidth=1.0, zorder=4)
        label(ax, x + 6.0, 94.0, METHOD_LABEL[method], size=5.4, color=INK, ha="left")
        x += 8.0 + len(METHOD_LABEL[method]) * 1.30

    label(
        ax,
        W / 2,
        5.0,
        "Outcome over the 32 cells: 29 Holm-significant improvements, 2 significant degradations, 1 inconclusive.  "
        "Restricting to the 26 recovery-eligible cells gives 26 improvements.\n"
        "A missing edge leaves the chain and star fits as gauge solutions, which are not counted as recovery evidence.",
        size=5.4,
        color=INK_MUTED,
    )

    return export(fig, "fig08_practical_identifiability")


if __name__ == "__main__":
    for path in build():
        print(path.name)
