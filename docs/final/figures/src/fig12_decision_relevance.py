"""Figure 12 -- decision relevance has not been established.

Section 5.6 reports a negative result in prose only.  This figure shows both
experiments behind it and the dev/test direction reversal the manuscript notes.

(a) the Phase-2 formal test: paired differences against the no-probe baseline,
    24 paired scenarios, with the frozen confidence intervals and
    Holm-adjusted p-values;
(b) the corrected exploratory decision rerun: success and safety-violation
    rates for the three policies on the dev and test seed sets;
(c) the same rerun's risk-adjusted utility, where the dev and test orderings
    disagree.

Sources: ``results/phase2_formal_test_v2_analysis/paired_comparisons.csv``,
``results/phase4_analysis/decision_dev_summary.csv``,
``decision_test_summary.csv`` and ``decision_dev_paired.csv``,
``decision_test_paired.csv``.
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

W, H = 172.0, 112.0

AX_A = (36.0, 16.0, 44.0, 72.0)
AX_B = (96.0, 52.0, 70.0, 34.0)
AX_C = (96.0, 16.0, 70.0, 20.0)

ALGORITHM_LABEL = {
    "active_probe_risk_aware": "active probe,\nrisk aware",
    "active_probe_static": "active probe,\nstatic",
    "oracle_risk_aware": "oracle,\nrisk aware",
    "random_probe_static": "random probe,\nstatic",
}
METHODS = ["no_probe", "oracle_abstain", "anchor_abstain"]
METHOD_LABEL = {"no_probe": "no probe", "oracle_abstain": "oracle abstain", "anchor_abstain": "anchor abstain"}
METHOD_COLOR = {"no_probe": INK_MUTED, "oracle_abstain": PURPLE, "anchor_abstain": BLUE}
SPLIT_COLOR = {"dev": TINT_GREY, "test": BLUE}


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_formal(fig) -> None:
    """(a) Phase-2 formal test paired differences."""
    ax = axes(fig, AX_A)
    paired = pd.read_csv(REPO_ROOT / "results" / "phase2_formal_test_v2_analysis" / "paired_comparisons.csv")
    paired = paired.loc[paired["metric"].isin(["success", "safety_violation"])]

    rows = []
    for metric in ("success", "safety_violation"):
        for algorithm in ALGORITHM_LABEL:
            match = paired.loc[(paired["algorithm"] == algorithm) & (paired["metric"] == metric)]
            if match.empty:
                continue
            record = match.iloc[0]
            rows.append(
                {
                    "algorithm": algorithm,
                    "metric": metric,
                    "mean": float(record["mean_difference"]) * 100.0,
                    "low": float(record["ci_low"]) * 100.0,
                    "high": float(record["ci_high"]) * 100.0,
                    "p_holm": float(record["p_holm"]),
                }
            )
    table = pd.DataFrame(rows)

    ax.axvline(0.0, color=INK, linewidth=0.8, zorder=2)
    positions = np.arange(len(table))[::-1]
    for position, row in zip(positions, table.itertuples()):
        significant = row.p_holm < 0.05
        colour = GREEN if (row.metric == "success" and significant) else (
            VERMILLION if (row.metric == "safety_violation" and significant) else INK_MUTED
        )
        ax.plot([row.low, row.high], [position, position], color=colour, linewidth=1.3, zorder=4)
        ax.plot([row.mean], [position], marker="o", markersize=3.6, color=colour, zorder=5)
        ax.annotate(
            f"{row.mean:+.1f} pp,  p = {row.p_holm:.3f}",
            xy=(max(row.high, 2.0), position),
            xytext=(4, 0),
            textcoords="offset points",
            fontsize=5.0,
            color=colour if significant else INK_MUTED,
            ha="left",
            va="center",
            weight="bold" if significant else "normal",
        )

    ax.axhline(len(table) / 2 - 0.5, color=HAIRLINE, linewidth=0.6, zorder=1)
    ax.set_yticks(
        positions,
        [f"{'success' if r.metric == 'success' else 'safety'}\n{ALGORITHM_LABEL[r.algorithm]}" for r in table.itertuples()],
    )
    ax.tick_params(axis="y", labelsize=4.8)
    ax.set_xlim(-60, 130)
    ax.set_xticks([-50, 0, 50, 100])
    ax.set_xlabel("paired difference versus no-probe baseline (pp)", fontsize=6.2, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="x")


def panel_rates(fig) -> None:
    """(b) corrected exploratory decision rerun: success and safety rates."""
    ax = axes(fig, AX_B)
    dev = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "decision_dev_summary.csv")
    test = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "decision_test_summary.csv")

    positions = np.arange(len(METHODS))
    width = 0.20
    series = [
        ("dev", "success_rate", TINT_GREY, ""),
        ("test", "success_rate", BLUE, ""),
        ("dev", "safety_rate", TINT_GREY, "///"),
        ("test", "safety_rate", VERMILLION, "///"),
    ]
    for index, (split, column, colour, hatch) in enumerate(series):
        frame = dev if split == "dev" else test
        values = []
        for method in METHODS:
            row = frame.loc[frame["method"] == method]
            values.append(float(row[column].iloc[0]) * 100.0)
        ax.bar(
            positions + (index - 1.5) * width,
            values,
            width=width * 0.92,
            color=colour,
            edgecolor=INK,
            linewidth=0.4,
            hatch=hatch,
            zorder=3,
        )

    ax.set_xticks(positions, [METHOD_LABEL[m] for m in METHODS])
    ax.tick_params(axis="x", labelsize=5.4)
    ax.set_ylim(0, 56)
    ax.set_yticks([0, 20, 40])
    ax.set_ylabel("episode rate (%)", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")


def panel_utility(fig) -> None:
    """(c) risk-adjusted utility, where dev and test orderings disagree."""
    ax = axes(fig, AX_C)
    dev = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "decision_dev_summary.csv")
    test = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "decision_test_summary.csv")

    positions = np.arange(len(METHODS))
    width = 0.32
    for offset, (frame, colour, hatch, name) in enumerate(
        ((dev, TINT_GREY, "", "dev"), (test, BLUE, "", "test"))
    ):
        values = []
        for method in METHODS:
            row = frame.loc[frame["method"] == method]
            values.append(float(row["utility"].iloc[0]))
        ax.bar(
            positions + (offset - 0.5) * width,
            values,
            width=width * 0.92,
            color=colour,
            edgecolor=INK,
            linewidth=0.4,
            hatch=hatch,
            zorder=3,
            label=name,
        )
        for x, value in zip(positions + (offset - 0.5) * width, values):
            ax.annotate(
                f"{value:+.3f}",
                xy=(x, value),
                xytext=(0, 3 if value >= 0 else -8),
                textcoords="offset points",
                fontsize=4.8,
                color=INK,
                ha="center",
                va="bottom" if value >= 0 else "top",
            )

    ax.axhline(0.0, color=INK, linewidth=0.8, zorder=2)
    ax.set_xticks(positions, [METHOD_LABEL[m] for m in METHODS])
    ax.tick_params(axis="x", labelsize=5.4)
    ax.set_ylim(-0.30, 0.30)
    ax.set_yticks([-0.2, 0.0, 0.2])
    ax.set_ylabel("utility", fontsize=6.4, color=INK, labelpad=2.0)
    tidy(ax, grid_axis="y")
    ax.legend(loc="upper right", fontsize=5.0, frameon=False, handlelength=1.0,
              labelspacing=0.2, borderaxespad=0.2, ncol=2)


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    panel_formal(fig)
    panel_rates(fig)
    panel_utility(fig)

    # key for panel (b)
    entries = [
        (TINT_GREY, "", "dev success"),
        (BLUE, "", "test success"),
        (TINT_GREY, "///", "dev safety"),
        (VERMILLION, "///", "test safety"),
    ]
    x = 96.0
    for colour, hatch, text in entries:
        ax.add_patch(
            __import__("matplotlib").patches.Rectangle(
                (x, 94.4), 3.0, 2.4, facecolor=colour, edgecolor=INK, linewidth=0.4, hatch=hatch, zorder=3
            )
        )
        label(ax, x + 4.0, 95.6, text, size=5.0, color=INK, ha="left")
        x += 6.0 + len(text) * 1.18

    for letter, x, y in (("a", 3.0, 104.0), ("b", 91.0, 104.0), ("c", 91.0, 43.5)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 104.0, "Phase-2 formal test", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 97.6, 104.0, "Corrected exploratory decision rerun", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 97.6, 43.5, "Risk-adjusted utility", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        9.6,
        99.4,
        "24 paired scenarios against the no-probe baseline;\n"
        "the declared utility hypothesis was not met.",
        size=5.3,
        color=INK_MUTED,
        ha="left",
    )
    label(
        ax,
        W / 2,
        4.4,
        "(a) frozen intervals and Holm-adjusted p-values.   "
        "(b), (c) dev seeds 54001-54024 and test seeds 55001-55024, n = 24 each, fixed threshold 0.62; "
        "the rerun followed review and is exploratory.\n"
        "No success or safety contrast in either experiment survives Holm correction, and the dev and test utility orderings disagree.",
        size=5.3,
        color=INK_MUTED,
    )

    return export(fig, "fig12_decision_relevance")


if __name__ == "__main__":
    for path in build():
        print(path.name)
