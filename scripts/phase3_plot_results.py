"""Plot Phase-3 friction mixing and inference results."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def plot_two_block(output_dir: Path) -> None:
    frame = pd.read_json(ROOT / "results" / "phase3_two_block_mixing.jsonl", lines=True)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharex=True, sharey=True)
    for ax, rule in zip(axes, ("max", "geometric", "min")):
        group = frame.loc[frame["mixing_rule"] == rule]
        ax.scatter(group["theoretical_mixed_friction"], group["peak_friction_ratio"], alpha=0.7, s=28)
        low, high = 0.1, 0.85
        ax.plot([low, high], [low, high], "k--", linewidth=1)
        ax.set_title(rule)
        ax.set_xlabel("Theoretical mixed friction")
        ax.set_ylabel("Observed peak force ratio")
        ax.grid(alpha=0.25)
    fig.suptitle("Controlled two-block friction mixing")
    fig.tight_layout()
    fig.savefig(output_dir / "two_block_mixing.png", dpi=180, bbox_inches="tight")
    fig.savefig(output_dir / "two_block_mixing.svg", bbox_inches="tight")
    plt.close(fig)


def plot_inference(output_dir: Path) -> None:
    summary = pd.read_csv(ROOT / "results" / "phase3_inference_confirmation_analysis" / "summary.csv")
    summary = summary.loc[summary["method"].isin(["aggregate_direct", "pairwise_max", "pairwise_geometric", "pairwise_min"])]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    labels = []
    positions = []
    values = []
    colors = []
    color_map = {"aggregate_direct": "tab:gray", "pairwise_max": "tab:blue", "pairwise_geometric": "tab:green", "pairwise_min": "tab:orange"}
    for row_index, (_, row) in enumerate(summary.iterrows()):
        labels.append(f"{row['mixing_rule']}\n{row['method']}")
        positions.append(row_index)
        values.append(row["mae"])
        colors.append(color_map[row["method"]])
    axes[0].bar(positions, values, color=colors)
    axes[0].set_xticks(positions, labels, rotation=60, ha="right")
    axes[0].set_ylabel("Target friction MAE")
    axes[0].set_title("Point estimation")
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(positions, summary["coverage95"], color=colors)
    axes[1].set_xticks(positions, labels, rotation=60, ha="right")
    axes[1].set_ylabel("95% interval coverage")
    axes[1].set_ylim(0, 1.05)
    axes[1].set_title("Calibration coverage")
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle("Fresh 24-seed Jenga confirmation")
    fig.tight_layout()
    fig.savefig(output_dir / "inference_summary.png", dpi=180, bbox_inches="tight")
    fig.savefig(output_dir / "inference_summary.svg", bbox_inches="tight")
    plt.close(fig)


def plot_extraction_effect(output_dir: Path) -> None:
    frame = pd.read_json(ROOT / "results" / "phase3_mixing_extraction_confirmation.jsonl", lines=True)
    summary = frame.groupby("mixing_rule").agg(success=("success", "mean"), safety=("safety_violation", "mean"))
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    x = np.arange(len(summary))
    width = 0.35
    ax.bar(x - width / 2, summary["success"], width, label="Success rate")
    ax.bar(x + width / 2, summary["safety"], width, label="Safety violation rate")
    ax.set_xticks(x, summary.index)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Episode rate")
    ax.set_title("Friction mixing changes task outcomes (24 paired seeds)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_dir / "mixing_extraction_effect.png", dpi=180, bbox_inches="tight")
    fig.savefig(output_dir / "mixing_extraction_effect.svg", bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    output_dir = ROOT / "results" / "phase3_figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    plot_two_block(output_dir)
    plot_inference(output_dir)
    plot_extraction_effect(output_dir)
    print(json.dumps({"output_dir": str(output_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
