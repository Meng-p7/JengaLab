"""Figure 1 -- the measurement-validity audit: question, four claims, evidence, verdicts.

This is deliberately organised by *claim* rather than by project phase.  The
manuscript's contribution is the separation of four claims that probe-based
friction estimation usually conflates, so the figure shows the four claims, the
evidence that tests each one, and the verdict each one received.

Every label is taken from the manuscript (sections 1.1, 3.4 and the section 5.7
hypothesis-audit table).  No numeric result is invented here.
"""

from __future__ import annotations

from jengalab_figstyle import (
    AMBER,
    GREEN,
    INK,
    INK_MUTED,
    PANEL_FILL,
    TINT_AMBER,
    TINT_GREEN,
    TINT_GREY,
    TINT_VERMILLION,
    VERMILLION,
    apply_style,
    arrow,
    blank_canvas,
    box,
    chip,
    export,
    hairline_h,
    hairline_v,
    label,
)

W, H = 172.0, 119.0

# Column geometry (millimetres)
X_CLAIM, W_CLAIM = 3.0, 37.0
X_EVID, W_EVID = 43.0, 76.0
X_VERD, W_VERD = 122.0, 47.0

TOP = 96.0
ROW_H = 19.0
ROW_GAP = 3.6
HEADER_Y = TOP + 2.0

ROWS = [
    {
        "claim": "Observation\nsemantics",
        "question": "What latent quantity does a\nforce ratio actually observe?",
        "evidence": [
            "Mixing-rule algebra for max / geometric / min",
            "Controlled two-body contacts (81 cells)",
            "Pyramidal vs elliptic cone-scalar controls",
        ],
        "verdict": "Rejected as stated",
        "verdict_fill": TINT_VERMILLION,
        "verdict_edge": VERMILLION,
        "finding": "A probe observes mixed contact friction,\nnot the target block's own coefficient.",
    },
    {
        "claim": "Structural\nidentifiability",
        "question": "Is the per-body friction vector\nuniquely determined?",
        "evidence": [
            "Unsigned-incidence rank classification",
            "33,860-graph componentwise oracle, 0 mismatch",
            "Exact max / min feasible-set solver",
        ],
        "verdict": "Supported, conditional",
        "verdict_fill": TINT_GREEN,
        "verdict_edge": GREEN,
        "finding": "Non-bipartite components need no anchor;\nbipartite ones need one; max/min give bounds.",
    },
    {
        "claim": "Practical\nestimability",
        "question": "Does the estimator survive noise,\ndropout and misspecification?",
        "evidence": [
            "288-probe Jenga audit, 12 configurations",
            "12 force-noise x contact-dropout conditions",
            "Causal online stability filters",
        ],
        "verdict": "Rejected for max",
        "verdict_fill": TINT_AMBER,
        "verdict_edge": AMBER,
        "finding": "Exact recovery is fragile; robust order\nstatistics trade bias against coverage.",
    },
    {
        "claim": "Decision\nrelevance",
        "question": "Does a better estimate improve a\nsafety-constrained decision?",
        "evidence": [
            "Phase-2 formal test, 24 paired scenarios",
            "Common-state 48-seed extraction task",
            "Corrected exploratory decision rerun",
        ],
        "verdict": "Not established",
        "verdict_fill": TINT_GREY,
        "verdict_edge": INK_MUTED,
        "finding": "Safety sensitivity is confirmed; a\ndecision benefit has not been shown.",
    },
]


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    # ---- question band ----------------------------------------------------
    box(ax, 3.0, TOP + 8.6, W - 6.0, 9.4, facecolor=PANEL_FILL, edgecolor=INK, lw=0.8, radius=1.8)
    label(
        ax,
        W / 2,
        TOP + 13.3,
        "Given a simulator, mixing rule, contact graph, contact state and measurement pipeline,\n"
        "what does a friction probe identify — and when is that quantity decision-relevant?",
        size=7.6,
        weight="bold",
        color=INK,
    )

    # ---- column headers ---------------------------------------------------
    for x, w, text in (
        (X_CLAIM, W_CLAIM, "Claim"),
        (X_EVID, W_EVID, "Evidence that tests it"),
        (X_VERD, W_VERD, "Verdict"),
    ):
        label(ax, x + w / 2, HEADER_Y + 1.4, text, size=7.0, weight="bold", color=INK_MUTED)
    hairline_h(ax, HEADER_Y - 0.6, 3.0, W - 3.0, color=INK_MUTED, lw=0.6)

    # ---- rows -------------------------------------------------------------
    for index, row in enumerate(ROWS):
        y = TOP - (index + 1) * ROW_H - index * ROW_GAP
        yc = y + ROW_H / 2

        # claim block
        box(ax, X_CLAIM, y, W_CLAIM, ROW_H, facecolor=PANEL_FILL, edgecolor=INK, lw=0.7, radius=1.6)
        label(ax, X_CLAIM + W_CLAIM / 2, yc + 3.6, row["claim"], size=7.4, weight="bold", color=INK)
        label(ax, X_CLAIM + W_CLAIM / 2, yc - 3.6, row["question"], size=6.2, color=INK_MUTED)

        # evidence block
        box(ax, X_EVID, y, W_EVID, ROW_H, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.6)
        for j, item in enumerate(row["evidence"]):
            yy = y + ROW_H - 4.4 - j * 5.2
            ax.plot([X_EVID + 3.4], [yy], marker="o", markersize=1.5, color=INK_MUTED, zorder=4)
            label(ax, X_EVID + 5.6, yy, item, size=6.3, color=INK, ha="left")

        # verdict block
        box(ax, X_VERD, y, W_VERD, ROW_H, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.6)
        chip(
            ax,
            X_VERD + 2.6,
            y + ROW_H - 6.6,
            W_VERD - 5.2,
            5.4,
            row["verdict"],
            facecolor=row["verdict_fill"],
            edgecolor=row["verdict_edge"],
            size=6.6,
        )
        label(ax, X_VERD + W_VERD / 2, y + 5.0, row["finding"], size=6.1, color=INK)

        # connector from evidence to verdict
        arrow(
            ax,
            (X_EVID + W_EVID + 0.6, yc),
            (X_VERD - 0.6, yc),
            color=INK_MUTED,
            lw=0.7,
            mutation=5.0,
        )

        # "does not imply" marker between consecutive rows
        if index < len(ROWS) - 1:
            ymid = y - ROW_GAP / 2
            cx = X_CLAIM + W_CLAIM / 2
            ax.plot(
                [cx, cx],
                [y - 0.5, y - ROW_GAP + 0.5],
                color=INK_MUTED,
                linewidth=0.6,
                linestyle=(0, (1.2, 1.4)),
                zorder=3,
            )
            label(
                ax,
                cx + 2.4,
                ymid,
                "does not imply",
                size=5.6,
                color=INK_MUTED,
                ha="left",
            )

    # ---- footer -----------------------------------------------------------
    footer_y = TOP - len(ROWS) * ROW_H - (len(ROWS) - 1) * ROW_GAP - 6.4
    hairline_h(ax, footer_y + 5.4, 3.0, W - 3.0, color=INK_MUTED, lw=0.5)
    label(
        ax,
        W / 2,
        footer_y + 2.0,
        "Contribution: a reproducible audit that keeps these four claims apart. "
        "It does not propose a new friction law or a new graph theorem.",
        size=6.5,
        color=INK_MUTED,
    )

    return export(fig, "fig01_measurement_framework")


if __name__ == "__main__":
    for path in build():
        print(path.name)
