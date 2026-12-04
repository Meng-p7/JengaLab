"""Plot Phase-4 graph identifiability and saturated-contact results."""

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


def save_figure(fig, output_dir: Path, stem: str) -> None:
    fig.savefig(output_dir / f"{stem}.png", dpi=180, bbox_inches="tight")
    svg_path = output_dir / f"{stem}.svg"
    fig.savefig(svg_path, bbox_inches="tight")
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_path.read_text(encoding="utf-8").splitlines()) + "\n",
        encoding="utf-8",
    )
    plt.close(fig)


def plot_graph(output_dir: Path) -> None:
    frame = pd.read_csv(ROOT / "results" / "phase4_analysis" / "graph_summary.csv")
    frame = frame.loc[(frame["noise"] == 0.0) & (frame["rule"] == "geometric")]
    labels = [f"{row.graph}\nanchor={bool(row.anchored)}" for row in frame.itertuples()]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    colors = ["tab:green" if value else "tab:red" for value in frame["identifiable_rate"]]
    ax.bar(np.arange(len(frame)), frame["mae"], color=colors)
    ax.set_xticks(np.arange(len(frame)), labels, rotation=45, ha="right")
    ax.set_ylabel("Target friction MAE")
    ax.set_title("Geometric mixing: graph structure and anchors determine identifiability")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_figure(fig, output_dir, "graph_identifiability")


def plot_saturated(output_dir: Path) -> None:
    frame = pd.read_csv(ROOT / "results" / "phase4_analysis" / "contact_trace_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    geometric = frame.loc[
        (frame["rule"] == "geometric") & (frame["method"] == "speed_anchor_recovery")
    ]
    axes[0].bar(geometric["method"], geometric["mae"])
    axes[0].set_title("geometric anchor recovery")
    axes[0].set_ylabel("Target friction MAE")
    axes[0].tick_params(axis="x", rotation=35)
    axes[0].grid(axis="y", alpha=0.25)
    maximum = frame.loc[
        (frame["rule"] == "max") & (frame["method"] == "speed_upper_bound")
    ]
    axes[1].bar(maximum["method"], maximum["upper_bound_coverage"])
    axes[1].set_title("pyramidal-L1 max upper-bound coverage")
    axes[1].set_ylabel("Coverage")
    axes[1].set_ylim(0, 1.05)
    axes[1].tick_params(axis="x", rotation=35)
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle("Cone-aware speed-only observables")
    fig.tight_layout()
    save_figure(fig, output_dir, "saturated_recovery")


def plot_common_state(output_dir: Path) -> None:
    path = ROOT / "results" / "phase4_common_state_confirmation.jsonl"
    if not path.exists():
        path = ROOT / "results" / "phase4_common_state_extraction.jsonl"
    frame = pd.read_json(path, lines=True)
    summary = frame.groupby("rule").agg(success=("success", "mean"), safety=("safety_violation", "mean"))
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    x = np.arange(len(summary))
    width = 0.35
    ax.bar(x - width / 2, summary["success"], width, label="Success rate")
    ax.bar(x + width / 2, summary["safety"], width, label="Safety violation rate")
    ax.set_xticks(x, summary.index)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Episode rate")
    ax.set_title("Common initial state and fixed action")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_figure(fig, output_dir, "common_state_extraction")


def plot_practical(output_dir: Path) -> None:
    summary = pd.read_csv(ROOT / "results" / "phase4_practical_identifiability" / "summary.csv")
    pivot = summary.pivot_table(index="condition", columns="method", values="mae")
    fig, ax = plt.subplots(figsize=(11, 4.8))
    x = np.arange(len(pivot))
    width = 0.2
    for offset, method in enumerate(("prior", "aggregate_max_incident", "graph_ls", "oracle")):
        ax.bar(x + (offset - 1.5) * width, pivot[method], width, label=method)
    ax.set_xticks(x, pivot.index, rotation=35, ha="right")
    ax.set_ylabel("Mean target friction MAE")
    ax.set_title("Practical identifiability across graph families")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_figure(fig, output_dir, "practical_identifiability")


def plot_jenga_noise(output_dir: Path) -> None:
    summary = pd.read_csv(ROOT / "results" / "phase4_jenga_noise_identifiability" / "summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    geometric = summary.loc[(summary["rule"] == "geometric") & (summary["method"] == "anchor_recovery")]
    axes[0].plot(geometric["noise"], geometric["mae"], marker="o")
    axes[0].set_xlabel("Relative noise")
    axes[0].set_ylabel("Anchor recovery MAE")
    axes[0].set_title("Geometric anchor recovery")
    axes[0].grid(alpha=0.25)
    maximum = summary.loc[(summary["rule"] == "max") & (summary["method"] == "noisy_upper_estimate")]
    axes[1].plot(maximum["noise"], maximum["coverage"], marker="o")
    axes[1].set_xlabel("Relative noise")
    axes[1].set_ylabel("Upper-bound coverage")
    axes[1].set_ylim(0.0, 1.05)
    axes[1].set_title("Noisy max upper-estimate coverage")
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    save_figure(fig, output_dir, "jenga_noise_identifiability")


def main() -> int:
    output_dir = ROOT / "results" / "phase4_figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    plot_graph(output_dir)
    plot_saturated(output_dir)
    plot_common_state(output_dir)
    plot_practical(output_dir)
    plot_jenga_noise(output_dir)
    print(json.dumps({"output_dir": str(output_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
