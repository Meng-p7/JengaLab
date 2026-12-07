"""Figure 2 -- why a contact force ratio is not a per-body friction coefficient.

Three mechanisms, in the order the manuscript introduces them:

(a) the simulator combines two per-body coefficients into one contact
    coefficient, so the observable belongs to the *pair*;
(b) the cone geometry decides which tangential scalar is the boundary scalar;
(c) the contact state decides whether the ratio is on the boundary at all.

Panel (a) uses the recorded values of one real contact (seed 44001, ``max``
rule, target block 51 against anchor block 48).  Panel (b) is the analytic
cone geometry from manuscript section 3.3; the table under it gives the three
candidate scalars at the idealised 45-degree boundary point of each cone.
Panel (c) plots two real recorded contact traces from the same probe.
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
    TINT_AMBER,
    TINT_BLUE,
    TINT_GREEN,
    VERMILLION,
    apply_style,
    arrow,
    blank_canvas,
    box,
    export,
    label,
    line,
    tidy,
)

W, H = 172.0, 110.0

# Real recorded values (seed 44001, max rule, contact between blocks 51 and 48)
MU_TARGET = 0.5873233348936157
MU_OTHER = 0.60102352657121
MEASURED_RATIO = 0.6010235265712102

# Panel (a) geometry
BLOCK_X, BLOCK_W, BLOCK_H = 14.0, 26.0, 12.0
BODY_J_Y, BODY_I_Y = 50.0, 62.4

# Panel (b) cone axes and scalar table, millimetres on the canvas
CONE_X, CONE_Y, CONE_SIZE = 67.0, 50.0, 36.0
TABLE_X, TABLE_Y, TABLE_W, TABLE_H = 61.0, 6.0, 48.0, 24.0

# Panel (c) trace axes
TRACE_X, TRACE_Y, TRACE_W, TRACE_H = 121.0, 30.0, 46.0, 46.0


def draw_pair(ax) -> None:
    """Panel (a): the contact pair, the force components and the mixing rule."""
    box(ax, BLOCK_X, BODY_J_Y, BLOCK_W, BLOCK_H, facecolor=TINT_GREEN, edgecolor=GREEN, lw=1.0, radius=0.8, zorder=3)
    box(ax, BLOCK_X, BODY_I_Y, BLOCK_W, BLOCK_H, facecolor=TINT_BLUE, edgecolor=BLUE, lw=1.0, radius=0.8, zorder=3)

    label(ax, BLOCK_X + BLOCK_W / 2, BODY_I_Y + BLOCK_H + 3.4, "body i  (target block 51)", size=6.0, weight="bold", color=BLUE)
    label(ax, BLOCK_X + BLOCK_W / 2, BODY_J_Y - 3.4, "body j  (anchor block 48)", size=6.0, weight="bold", color=GREEN)

    label(ax, BLOCK_X + BLOCK_W - 1.4, BODY_I_Y + BLOCK_H / 2, rf"$\mu_i$ = {MU_TARGET:.4f}", size=6.2, color=BLUE, ha="right")
    label(ax, BLOCK_X + BLOCK_W - 1.4, BODY_J_Y + BLOCK_H / 2, rf"$\mu_j$ = {MU_OTHER:.4f}", size=6.2, color=GREEN, ha="right")

    interface_y = BODY_I_Y - 0.2
    line(ax, (BLOCK_X - 1.4, interface_y), (BLOCK_X + BLOCK_W + 1.4, interface_y), color=AMBER, lw=1.3, zorder=5)
    label(ax, BLOCK_X - 1.2, interface_y + 1.6, "contact interface", size=5.4, color=AMBER, ha="left", va="bottom")

    # normal force pair, drawn outside the blocks so it never crosses a label
    nx = 8.0
    arrow(ax, (nx, interface_y + 8.0), (nx, interface_y + 0.9), color=INK, lw=1.0, mutation=6.5, zorder=6)
    arrow(ax, (nx, interface_y - 8.0), (nx, interface_y - 0.9), color=INK, lw=1.0, mutation=6.5, zorder=6)
    label(ax, nx - 1.4, interface_y, "n", size=6.6, color=INK, ha="right", weight="bold")

    # tangential components, drawn to the right of the blocks
    arrow(ax, (BLOCK_X + BLOCK_W + 2.0, interface_y), (BLOCK_X + BLOCK_W + 12.0, interface_y), color=INK, lw=1.0, mutation=6.5, zorder=6)
    label(ax, BLOCK_X + BLOCK_W + 7.0, interface_y + 2.6, r"$t_1$ , $t_2$", size=6.6, color=INK, ha="center", weight="bold")

    mx, my, mw, mh = 3.0, 26.0, 55.0, 18.0
    box(ax, mx, my, mw, mh, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.4, zorder=2)
    label(ax, mx + mw / 2, my + mh - 3.2, "simulator mixing rule", size=6.2, weight="bold", color=INK)

    geometric = float(np.sqrt(MU_TARGET * MU_OTHER))
    rules = [
        ("max", max(MU_TARGET, MU_OTHER), BLUE),
        ("geometric", geometric, GREEN),
        ("min", min(MU_TARGET, MU_OTHER), VERMILLION),
    ]
    for index, (name, value, colour) in enumerate(rules):
        yy = my + mh - 7.8 - index * 4.0
        ax.plot([mx + 4.0], [yy], marker="s", markersize=2.6, color=colour, zorder=4)
        label(ax, mx + 6.4, yy, name, size=6.0, color=INK, ha="left")
        label(ax, mx + mw - 3.6, yy, rf"$\mu_{{ij}}$ = {value:.4f}", size=6.0, color=colour, ha="right", weight="bold")

    sy, sh = 6.0, 16.0
    box(ax, 3.0, sy, 55.0, sh, facecolor=TINT_AMBER, edgecolor=AMBER, lw=0.8, radius=1.4, zorder=2)
    label(ax, 30.5, sy + sh - 3.6, "the probe reads the pair, not the target", size=6.4, weight="bold", color=INK)
    label(
        ax,
        30.5,
        sy + 5.4,
        f"recorded ratio for this contact   {MEASURED_RATIO:.4f}\n"
        f"target block's own coefficient      {MU_TARGET:.4f}\n"
        "under max mixing the reading is the neighbour's value",
        size=6.0,
        color=INK,
    )


def draw_cones(fig, ax_canvas) -> None:
    """Panel (b): pyramidal versus elliptic boundary, plus the 45-degree scalars."""
    ax = fig.add_axes([CONE_X / W, CONE_Y / H, CONE_SIZE / W, CONE_SIZE / H])

    mu = 0.5
    theta = np.linspace(0, 2 * np.pi, 721)
    ax.plot(mu * np.cos(theta), mu * np.sin(theta), color=BLUE, linewidth=1.2, zorder=3)
    ax.plot([mu, 0, -mu, 0, mu], [0, mu, 0, -mu, 0], color=VERMILLION, linewidth=1.2, zorder=3)
    ax.plot([0, 0.66], [0, 0.66], color=HAIRLINE, linewidth=0.6, linestyle=(0, (2.5, 2.0)), zorder=1)
    ax.text(0.47, 0.49, "45°", fontsize=5.6, color=INK_MUTED, ha="left", va="bottom")

    ax.plot([0.25], [0.25], marker="o", markersize=4.6, color=VERMILLION, zorder=5)
    ax.plot([mu / np.sqrt(2)], [mu / np.sqrt(2)], marker="s", markersize=4.2, color=BLUE, zorder=5)

    ax.set_xlim(-0.62, 0.62)
    ax.set_ylim(-0.62, 0.62)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([-0.5, 0.0, 0.5])
    ax.set_yticks([-0.5, 0.0, 0.5])
    ax.set_xlabel(r"$t_1$ / n", fontsize=6.8, color=INK, labelpad=1.5)
    ax.set_ylabel(r"$t_2$ / n", fontsize=6.8, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="both")

    # cone key
    for index, (colour, text) in enumerate(
        ((VERMILLION, r"pyramidal   $(|t_1|+|t_2|)/n = \mu$"), (BLUE, r"elliptic   $\sqrt{t_1^2+t_2^2}/n = \mu$"))
    ):
        yy = TABLE_Y + TABLE_H + 5.6 + (1 - index) * 4.4
        ax_canvas.plot([TABLE_X + 1.0, TABLE_X + 5.0], [yy, yy], color=colour, linewidth=1.4, zorder=4)
        label(ax_canvas, TABLE_X + 6.4, yy, text, size=5.8, color=INK, ha="left")

    # scalar table at the idealised 45-degree boundary point
    box(ax_canvas, TABLE_X, TABLE_Y, TABLE_W, TABLE_H, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.4, zorder=2)
    label(
        ax_canvas,
        TABLE_X + TABLE_W / 2,
        TABLE_Y + TABLE_H - 3.0,
        "candidate scalars at the 45° boundary point",
        size=5.8,
        weight="bold",
        color=INK,
    )
    columns = [TABLE_X + 2.5, TABLE_X + 18.0, TABLE_X + 29.0, TABLE_X + 40.0]
    headers = ["", "L1 ratio", "Euclidean", "max"]
    for x, text in zip(columns, headers):
        label(ax_canvas, x, TABLE_Y + TABLE_H - 7.4, text, size=5.5, color=INK_MUTED, ha="left")
    line(ax_canvas, (TABLE_X + 2.0, TABLE_Y + TABLE_H - 9.6), (TABLE_X + TABLE_W - 2.0, TABLE_Y + TABLE_H - 9.6), color=HAIRLINE, lw=0.5)

    rows = [
        ("pyramidal", VERMILLION, ["0.500", "0.354", "0.250"], 0),
        ("elliptic", BLUE, ["0.707", "0.500", "0.354"], 1),
    ]
    for index, (name, colour, values, correct) in enumerate(rows):
        yy = TABLE_Y + TABLE_H - 13.0 - index * 5.0
        label(ax_canvas, columns[0], yy, name, size=5.8, color=colour, ha="left", weight="bold")
        for column_index, value in enumerate(values):
            is_correct = column_index == correct
            label(
                ax_canvas,
                columns[column_index + 1],
                yy,
                value,
                size=5.8,
                color=INK if is_correct else INK_MUTED,
                ha="left",
                weight="bold" if is_correct else "normal",
            )
    label(
        ax_canvas,
        TABLE_X + TABLE_W / 2,
        TABLE_Y + 2.4,
        "bold = the scalar that equals the boundary",
        size=5.3,
        color=INK_MUTED,
    )


def draw_state(fig, ax_canvas) -> None:
    """Panel (c): two real recorded contact traces from the same probe."""
    traces = pd.read_csv(DATA_DIR / "fig03_fig05_contact_traces.csv")
    ax = fig.add_axes([TRACE_X / W, TRACE_Y / H, TRACE_W / W, TRACE_H / H])

    saturated = traces.loc[traces["tag"] == "saturated"]
    stick = traces.loc[traces["tag"] == "stick"]
    expected = float(saturated["expected_mixed_friction"].iloc[0])
    stick_peak = float(stick["tangent_l1_ratio"].max())

    ax.plot(
        saturated["time_s"],
        saturated["tangent_l1_ratio"],
        color=GREEN,
        linewidth=1.1,
        marker="o",
        markersize=1.9,
        markevery=3,
        zorder=4,
    )
    ax.plot(
        stick["time_s"],
        stick["tangent_l1_ratio"],
        color=AMBER,
        linewidth=1.1,
        marker="s",
        markersize=1.9,
        markevery=3,
        zorder=4,
    )
    ax.axhline(expected, color=INK, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=3)
    ax.text(
        0.015,
        expected * 1.015,
        f" theoretical mixed friction {expected:.4f}",
        transform=ax.get_yaxis_transform(),
        fontsize=5.6,
        color=INK,
        ha="left",
        va="bottom",
    )

    ax.set_xlabel("simulation time (s)", fontsize=6.8, color=INK, labelpad=1.5)
    ax.set_ylabel(r"pyramidal L1 ratio   $(|t_1|+|t_2|)/n$", fontsize=6.8, color=INK, labelpad=1.5)
    ax.set_ylim(0.0, expected * 1.24)
    tidy(ax, grid_axis="y")

    entries = [
        (GREEN, "o", f"block {int(saturated['other_block'].iloc[0])}: reaches the boundary"),
        (AMBER, "s", f"block {int(stick['other_block'].iloc[0])}: peak {stick_peak:.4f}, stays inside"),
    ]
    for index, (colour, marker, text) in enumerate(entries):
        yy = 20.0 - index * 4.8
        ax_canvas.plot([TRACE_X], [yy], marker=marker, markersize=3.0, color=colour, zorder=4)
        ax_canvas.plot([TRACE_X + 2.0, TRACE_X + 6.0], [yy, yy], color=colour, linewidth=1.1, zorder=4)
        label(ax_canvas, TRACE_X + 7.6, yy, text, size=5.6, color=INK, ha="left")


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    draw_pair(ax)
    draw_cones(fig, ax)
    draw_state(fig, ax)

    for letter, x, y in (("a", 3.0, 104.5), ("b", 61.0, 104.5), ("c", 117.0, 104.5)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 104.5, "The observable belongs to the pair", size=7.4, weight="bold", color=INK, ha="left")
    label(ax, 67.6, 104.5, "The cone fixes the scalar", size=7.4, weight="bold", color=INK, ha="left")
    label(ax, 123.6, 104.5, "The state decides validity", size=7.4, weight="bold", color=INK, ha="left")

    label(
        ax,
        W / 2,
        2.4,
        "Panels (a) and (c): seed 44001, max mixing, target block 51, pyramidal cone. "
        "Both contacts in (c) share the same theoretical mixed friction.",
        size=5.8,
        color=INK_MUTED,
    )

    return export(fig, "fig02_contact_mechanism")


if __name__ == "__main__":
    for path in build():
        print(path.name)
