"""Plot Phase-5 generalization and online-detector results."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "phase5_figures"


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


def plot_dropout() -> None:
    summary = pd.read_csv(ROOT / "results" / "phase5_analysis" / "detector_summary.csv")
    grouped = summary.groupby(["target", "detector"])["dropout_rate"].mean().unstack()
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    x = np.arange(len(grouped))
    width = 0.2
    for offset, detector in enumerate(("stable5", "stable10", "plateau5")):
        ax.bar(x + (offset - 1) * width, grouped[detector], width, label=detector)
    ax.set_xticks(x, grouped.index)
    ax.set_xlabel("Target block")
    ax.set_ylabel("Neighbor dropout rate")
    ax.set_title("Causal online filters drop contacts without improving force ratios")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_figure(fig, "online_detector_dropout")


def plot_paired_effects() -> None:
    paired = pd.read_csv(ROOT / "results" / "phase5_analysis" / "paired_detector_gain.csv")
    grouped = paired.groupby("detector")["mean_abs_error_difference"].agg(["mean", "std"])
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    colors = ["tab:red" if value >= 0 else "tab:green" for value in grouped["mean"]]
    ax.bar(grouped.index, grouped["mean"], yerr=grouped["std"], color=colors, capsize=4)
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_ylabel("Mean paired MAE change vs speed")
    ax.set_title("No online detector improves the primary endpoint")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_figure(fig, "online_detector_paired_effect")


def plot_speed_generalization() -> None:
    summary = pd.read_csv(ROOT / "results" / "phase5_analysis" / "target_summary.csv")
    speed = summary.loc[summary["detector"] == "speed"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    geometric = speed.loc[speed["rule"] == "geometric"]
    axes[0].bar(geometric["target"].astype(str) + "/" + geometric["direction"].astype(str), geometric["target_mae"])
    axes[0].set_title("Geometric anchor recovery MAE")
    axes[0].set_ylabel("MAE")
    axes[0].tick_params(axis="x", rotation=45)
    axes[0].grid(axis="y", alpha=0.25)
    maximum = speed.loc[speed["rule"] == "max"]
    axes[1].bar(maximum["target"].astype(str) + "/" + maximum["direction"].astype(str), maximum["coverage"])
    axes[1].set_title("Max upper-bound coverage")
    axes[1].set_ylabel("Coverage")
    axes[1].set_ylim(0, 1.05)
    axes[1].tick_params(axis="x", rotation=45)
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle("Speed-only pyramidal-L1 observables generalize across top-layer targets")
    fig.tight_layout()
    save_figure(fig, "speed_generalization")


def main() -> int:
    plot_dropout()
    plot_paired_effects()
    plot_speed_generalization()
    print(json.dumps({"output_dir": str(OUTPUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
