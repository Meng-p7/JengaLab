"""Plot Phase-6 noise and dropout robustness results."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "phase6_figures"


def save_figure(fig, stem: str) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT / f"{stem}.png", dpi=180, bbox_inches="tight")
    svg_path = OUTPUT / f"{stem}.svg"
    fig.savefig(svg_path, bbox_inches="tight")
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_path.read_text(encoding="utf-8").splitlines()) + "\n",
        encoding="utf-8",
    )
    plt.close(fig)


def plot_neighbor_error() -> None:
    summary = pd.read_csv(ROOT / "results" / "phase6_analysis" / "condition_summary.csv")
    confirmatory = summary.loc[summary["split"] == "confirmatory"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, dropout in zip(axes, (0.0, 0.05, 0.10)):
        group = confirmatory.loc[confirmatory["dropout_rate"] == dropout]
        for aggregator in ("max", "top3_mean", "top5_median", "q95", "stable5_max"):
            line = group.loc[group["aggregator"] == aggregator].sort_values("force_cv")
            ax.plot(line["force_cv"], line["mean_neighbor_abs_error"], marker="o", label=aggregator)
        ax.set_title(f"Dropout {dropout:.0%}")
        ax.set_xlabel("Force noise CV")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Mean neighbor absolute error")
    axes[-1].legend(fontsize=8)
    fig.suptitle("Robust aggregation under force noise and contact dropout")
    fig.tight_layout()
    save_figure(fig, "neighbor_error_noise")


def plot_max_coverage() -> None:
    summary = pd.read_csv(ROOT / "results" / "phase6_analysis" / "condition_summary.csv")
    confirmatory = summary.loc[(summary["split"] == "confirmatory") & (summary["coverage"].notna())]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    for dropout in (0.0, 0.05, 0.10):
        for aggregator in ("max", "top3_mean", "top5_median", "q95", "stable5_max"):
            line = confirmatory.loc[
                (confirmatory["dropout_rate"] == dropout) & (confirmatory["aggregator"] == aggregator)
            ].sort_values("force_cv")
            if len(line):
                ax.plot(line["force_cv"], line["coverage"], marker="o", label=f"{aggregator}/drop{dropout:.0%}")
    ax.axhline(0.95, color="black", linestyle="--", linewidth=0.8)
    ax.set_xlabel("Force noise CV")
    ax.set_ylabel("Max-rule target coverage")
    ax.set_ylim(0, 1.05)
    ax.set_title("Bias-coverage tradeoff")
    ax.legend(fontsize=7, ncol=2)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    save_figure(fig, "max_coverage_noise")


def plot_paired_effects() -> None:
    paired = pd.read_csv(ROOT / "results" / "phase6_analysis" / "paired_seed_tests.csv")
    grouped = paired.groupby("aggregator")["mean_abs_error_difference"].agg(["mean", "std"])
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    colors = ["tab:green" if value < 0 else "tab:red" for value in grouped["mean"]]
    ax.bar(grouped.index, grouped["mean"], yerr=grouped["std"], color=colors, capsize=4)
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_ylabel("Mean paired neighbor-error change vs max")
    ax.set_title("Confirmatory seed-level aggregator effects")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_figure(fig, "paired_aggregator_effects")


def main() -> int:
    plot_neighbor_error()
    plot_max_coverage()
    plot_paired_effects()
    print(json.dumps({"output_dir": str(OUTPUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
