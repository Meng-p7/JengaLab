"""Figure 5 -- the measurement pipeline and the observable / oracle boundary.

The chain is the experimental flow of manuscript section 4.2.  The point of the
figure is the boundary: the oracle fields (true per-body friction, theoretical
mixed friction) are stored separately and reach only the evaluation stage, so
no detector or aggregator can consume them.  This is the safeguard the final
adversarial review required the manuscript to make explicit.
"""

from __future__ import annotations

from jengalab_figstyle import (
    AMBER,
    BLUE,
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
    PANEL_FILL,
    TINT_AMBER,
    TINT_BLUE,
    TINT_GREY,
    VERMILLION,
    apply_style,
    arrow,
    blank_canvas,
    box,
    export,
    label,
    line,
)

W, H = 172.0, 104.0

STAGES = [
    ("Probe input", "force ramp 0 to 0.22 N\nover 0.45 s along the\ntarget's long axis", TINT_BLUE, BLUE),
    ("Simulator step", "MuJoCo 4.1.0, dt 0.002 s\nmj_step then mj_forward\nso geometry, force and\nvelocity share one state", PANEL_FILL, INK),
    ("Contact trace", "per target contact\nand step: n, t1, t2,\nslip speed, contact\nframe, partner block", PANEL_FILL, INK),
    ("State selection\nand aggregation", "causal slip-speed\nthreshold, then\nmax / q95 / top-k /\nstable5-max over time", PANEL_FILL, INK),
    ("Neighbour reduction", "per-neighbour ratio\nreduced to one target\nestimate; dropouts\npenalised", PANEL_FILL, INK),
    ("Evaluation", "estimate compared with\nthe oracle frictions\nand with task outcomes", TINT_AMBER, AMBER),
]

BOX_Y, BOX_H = 58.0, 24.0
GAP = 3.6
BOX_W = (W - 6.0 - (len(STAGES) - 1) * GAP) / len(STAGES)

OBSERVABLE_FIELDS = [
    "contact id and partner block",
    "contact position and frame",
    "normal force n",
    "tangential components t1, t2",
    "pyramidal L1 and elliptic L2 ratios",
    "maximum tangential component",
    "tangential slip speed",
]

ORACLE_FIELDS = [
    "true per-body friction",
    "mixed contact friction",
    "table friction",
]


def stage_x(index: int) -> float:
    return 3.0 + index * (BOX_W + GAP)


def draw_chain(ax) -> None:
    for index, (title, body, face, edge) in enumerate(STAGES):
        x = stage_x(index)
        box(ax, x, BOX_Y, BOX_W, BOX_H, facecolor=face, edgecolor=edge, lw=0.8, radius=1.4, zorder=3)
        label(ax, x + BOX_W / 2, BOX_Y + BOX_H - 3.4, title, size=6.2, weight="bold", color=INK)
        label(ax, x + BOX_W / 2, BOX_Y + BOX_H / 2 - 3.0, body, size=5.1, color=INK)
        if index < len(STAGES) - 1:
            arrow(
                ax,
                (x + BOX_W + 0.5, BOX_Y + BOX_H / 2),
                (x + BOX_W + GAP - 0.5, BOX_Y + BOX_H / 2),
                color=INK_MUTED,
                lw=0.9,
                mutation=6.0,
                zorder=5,
            )


def draw_namespaces(ax) -> None:
    """Observable and oracle bands, with the hard boundary between them."""
    boundary_x = stage_x(5) - GAP / 2

    band_y, band_h = 47.0, 7.4
    box(ax, 3.0, band_y, boundary_x - 3.0, band_h, facecolor=TINT_BLUE, edgecolor=BLUE, lw=0.7, radius=1.0, zorder=2)
    label(
        ax,
        (3.0 + boundary_x) / 2,
        band_y + band_h / 2,
        "observable namespace  —  the only inputs any detector or aggregator may read",
        size=6.0,
        weight="bold",
        color=BLUE,
    )
    box(ax, boundary_x, band_y, W - 3.0 - boundary_x, band_h, facecolor=TINT_AMBER, edgecolor=AMBER, lw=0.7, radius=1.0, zorder=2)
    label(
        ax,
        (boundary_x + W - 3.0) / 2,
        band_y + band_h / 2,
        "oracle namespace",
        size=6.0,
        weight="bold",
        color=AMBER,
    )

    line(ax, (boundary_x, 42.0), (boundary_x, BOX_Y + BOX_H + 3.0), color=VERMILLION, lw=1.0, linestyle=(0, (3.0, 2.0)), zorder=6)
    label(
        ax,
        boundary_x - 1.6,
        BOX_Y + BOX_H + 5.2,
        "oracle fields never enter the detectors",
        size=5.8,
        weight="bold",
        color=VERMILLION,
        ha="right",
    )


def draw_fields(ax) -> None:
    """What is actually recorded on each side of the boundary."""
    boundary_x = stage_x(5) - GAP / 2
    panel_y, panel_h = 6.0, 32.0

    box(ax, 3.0, panel_y, boundary_x - 3.0, panel_h, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.4, zorder=2)
    label(ax, 6.0, panel_y + panel_h - 3.6, "recorded for every target contact", size=6.2, weight="bold", color=INK, ha="left")
    for index, text in enumerate(OBSERVABLE_FIELDS):
        yy = panel_y + panel_h - 8.4 - index * 3.5
        ax.plot([6.6], [yy], marker="o", markersize=1.4, color=BLUE, zorder=4)
        label(ax, 8.6, yy, text, size=5.4, color=INK, ha="left")

    box(ax, boundary_x, panel_y, W - 3.0 - boundary_x, panel_h, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.4, zorder=2)
    label(ax, boundary_x + 3.0, panel_y + panel_h - 3.6, "stored separately", size=6.2, weight="bold", color=INK, ha="left")
    for index, text in enumerate(ORACLE_FIELDS):
        yy = panel_y + panel_h - 8.4 - index * 3.5
        ax.plot([boundary_x + 3.6], [yy], marker="o", markersize=1.4, color=AMBER, zorder=4)
        label(ax, boundary_x + 5.6, yy, text, size=5.2, color=INK, ha="left")

    label(
        ax,
        boundary_x + 3.0,
        panel_y + 6.0,
        "never a detector input",
        size=5.2,
        color=AMBER,
        ha="left",
        weight="bold",
    )
    label(
        ax,
        boundary_x + 3.0,
        panel_y + 2.2,
        "scoring reference only",
        size=5.2,
        color=INK_MUTED,
        ha="left",
    )


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    draw_chain(ax)
    draw_namespaces(ax)
    draw_fields(ax)

    label(ax, 3.0, 97.5, "Measurement pipeline", size=7.6, weight="bold", color=INK, ha="left")
    label(
        ax,
        3.0,
        93.0,
        "The estimate is produced entirely inside the observable namespace; the oracle is only ever a scoring reference.",
        size=6.0,
        color=INK_MUTED,
        ha="left",
    )

    return export(fig, "fig05_measurement_pipeline")


if __name__ == "__main__":
    for path in build():
        print(path.name)
