"""Figure 6 -- mixing semantics change task safety, not a confirmed success ranking.

Section 5.1 of the manuscript reports this result in prose only.  Both panels are
drawn from the frozen Phase-4 common-state confirmation experiment.

(a) per-rule rates from ``results/phase4_common_state_confirmation.jsonl``.
    Intervals are Wilson 95 % score intervals for a binomial proportion with
    n = 48 seeds; they are a deterministic function of the recorded counts and
    are labelled as such.
(b) paired differences and Holm-adjusted p-values copied verbatim from
    ``results/phase4_analysis/common_state_confirmation_paired.csv``.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from jengalab_figstyle import (
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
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

W, H = 172.0, 96.0

AX_A = (15.0, 16.0, 62.0, 62.0)
AX_B = (95.0, 16.0, 70.0, 62.0)

RULES = ["max", "geometric", "min"]
CONTRASTS = ["max_minus_min", "max_minus_geometric", "geometric_minus_min"]
CONTRAST_LABEL = {
    "max_minus_min": "max − min",
    "max_minus_geometric": "max − geometric",
    "geometric_minus_min": "geometric − min",
}
METRICS = ["safety_violation", "success"]
METRIC_LABEL = {"safety_violation": "safety violation", "success": "success"}


def wilson(count: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    p = count / total
    denominator = 1.0 + z**2 / total
    centre = (p + z**2 / (2 * total)) / denominator
    half = z * np.sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def axes(fig, rect):
    left, bottom, width, height = rect
    return fig.add_axes([left / W, bottom / H, width / W, height / H])


def panel_rates(fig) -> None:
    ax = axes(fig, AX_A)
    rows = []
    with (REPO_ROOT / "results" / "phase4_common_state_confirmation.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            rows.append(json.loads(line))
    frame = pd.DataFrame(rows)

    width = 0.36
    positions = np.arange(len(RULES))
    for offset, metric, hatch in ((-width / 2, "success", ""), (width / 2, "safety_violation", "///")):
        rates, lows, highs, counts = [], [], [], []
        for rule in RULES:
            subset = frame.loc[frame["rule"] == rule]
            total = len(subset)
            count = int(subset[metric].sum())
            low, high = wilson(count, total)
            rates.append(count / total)
            lows.append(low)
            highs.append(high)
            counts.append((count, total))
        ax.bar(
            positions + offset,
            rates,
            width=width * 0.94,
            color="#FFFFFF" if hatch else TINT_GREY,
            edgecolor=INK,
            linewidth=0.5,
            hatch=hatch,
            zorder=3,
        )
        ax.errorbar(
            positions + offset,
            rates,
            yerr=[np.array(rates) - np.array(lows), np.array(highs) - np.array(rates)],
            fmt="none",
            ecolor=INK,
            elinewidth=0.8,
            capsize=2.2,
            capthick=0.8,
            zorder=5,
        )
        for x, rate, (count, total) in zip(positions + offset, rates, counts):
            ax.annotate(
                f"{count}/{total}",
                xy=(x, rate),
                xytext=(0, 3),
                textcoords="offset points",
                fontsize=5.2,
                color=INK_MUTED,
                ha="center",
                va="bottom",
            )

    ax.set_xticks(positions, RULES)
    ax.set_xlim(-0.6, len(RULES) - 0.4)
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax.set_ylabel("episode rate", fontsize=6.8, color=INK, labelpad=2.0)
    ax.set_xlabel("friction mixing rule", fontsize=6.8, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="y")

    # legend as two small patches on the canvas
    return ax


def panel_contrasts(fig) -> None:
    ax = axes(fig, AX_B)
    paired = pd.read_csv(REPO_ROOT / "results" / "phase4_analysis" / "common_state_confirmation_paired.csv")

    rows = []
    for metric in METRICS:
        for contrast in CONTRASTS:
            match = paired.loc[(paired["contrast"] == contrast) & (paired["metric"] == metric)]
            if match.empty:
                continue
            record = match.iloc[0]
            rows.append(
                {
                    "metric": metric,
                    "contrast": contrast,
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
        colour = VERMILLION if (row.metric == "safety_violation" and significant) else (
            GREEN if (row.metric == "success" and significant) else INK_MUTED
        )
        ax.plot([row.low, row.high], [position, position], color=colour, linewidth=1.4, zorder=4)
        ax.plot([row.mean], [position], marker="o", markersize=4.0, color=colour, zorder=5)
        ax.annotate(
            f"{row.mean:+.1f} pp,  Holm p = {row.p_holm:.4f}" if row.p_holm < 0.01 else f"{row.mean:+.1f} pp,  Holm p = {row.p_holm:.3f}",
            xy=(max(row.high, 2.0), position),
            xytext=(4, 0),
            textcoords="offset points",
            fontsize=5.3,
            color=colour if significant else INK_MUTED,
            ha="left",
            va="center",
            weight="bold" if significant else "normal",
        )

    ax.set_yticks(positions, [f"{METRIC_LABEL[r.metric]}\n{CONTRAST_LABEL[r.contrast]}" for r in table.itertuples()])
    ax.tick_params(axis="y", labelsize=5.6)
    ax.set_xlim(-60, 190)
    ax.set_ylim(-0.7, len(table) - 0.3)
    ax.set_xticks([-50, 0, 50, 100, 150])
    ax.set_xlabel("paired difference in episode rate (percentage points)", fontsize=6.8, color=INK, labelpad=1.5)
    tidy(ax, grid_axis="x")


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    panel_rates(fig)
    panel_contrasts(fig)

    # legend for panel (a), drawn on the canvas above the axes
    legend_y = 82.0
    for index, (hatch, text) in enumerate((("", "success rate"), ("///", "safety-violation rate"))):
        x = 15.0 + index * 32.0
        ax.add_patch(
            __import__("matplotlib").patches.Rectangle(
                (x, legend_y - 1.3),
                4.2,
                2.6,
                facecolor="#FFFFFF" if hatch else TINT_GREY,
                edgecolor=INK,
                linewidth=0.5,
                hatch=hatch,
                zorder=3,
            )
        )
        label(ax, x + 5.4, legend_y, text, size=5.8, color=INK, ha="left")

    for letter, x, y in (("a", 3.0, 88.0), ("b", 86.0, 88.0)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 88.0, "Rates under restored common initial states", size=7.2, weight="bold", color=INK, ha="left")
    label(ax, 92.6, 88.0, "Paired contrasts", size=7.2, weight="bold", color=INK, ha="left")

    label(
        ax,
        W / 2,
        4.2,
        "48 paired seeds; qpos/qvel and actions are identical across rules.\n"
        "(a) bars show recorded counts with Wilson 95 % intervals for n = 48.   "
        "(b) intervals and Holm-adjusted p-values are the frozen paired analysis.",
        size=5.5,
        color=INK_MUTED,
    )

    return export(fig, "fig06_mixing_task_safety")


if __name__ == "__main__":
    for path in build():
        print(path.name)
