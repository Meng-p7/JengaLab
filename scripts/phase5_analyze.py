"""Analyze Phase-5 multi-target online-saturation experiments."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.analysis import holm_adjust
from jengalab.phase5.online_saturation import DETECTORS


def read_rows(path: Path) -> list[dict]:
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            return [json.loads(line) for line in handle]
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def build_neighbor_episodes(rows: list[dict]) -> pd.DataFrame:
    episodes = []
    for row in rows:
        speed = row["observable"]["detectors"]["speed"]["selected_max"]
        expected = row["oracle"]["neighbor_expected"]
        for detector in DETECTORS:
            selected = row["observable"]["detectors"][detector]["selected_max"]
            for neighbor, speed_ratio in speed.items():
                truth = float(expected[neighbor])
                speed_error = abs(float(speed_ratio) - truth)
                if neighbor in selected:
                    error = abs(float(selected[neighbor]) - truth)
                    dropout = False
                else:
                    error = 1.0
                    dropout = True
                episodes.append(
                    {
                        "rule": row["rule"],
                        "target": row["target"],
                        "direction": row["direction"],
                        "seed": row["seed"],
                        "detector": detector,
                        "neighbor": int(neighbor),
                        "truth": truth,
                        "speed_ratio": float(speed_ratio),
                        "selected_ratio": float(selected[neighbor]) if neighbor in selected else None,
                        "abs_error": error,
                        "speed_abs_error": speed_error,
                        "dropout": dropout,
                    }
                )
    return pd.DataFrame(episodes)


def build_target_episodes(rows: list[dict]) -> pd.DataFrame:
    episodes = []
    for row in rows:
        truth = float(row["oracle"]["true_target_friction"])
        anchor = int(row["oracle"]["anchor_block"])
        anchor_mu = float(row["oracle"]["anchor_true_friction"])
        for detector in DETECTORS:
            selected = row["observable"]["detectors"][detector]["selected_max"]
            if row["rule"] == "max":
                estimate = min(selected.values()) if selected else None
                covered = float(estimate >= truth) if estimate is not None else 0.0
                error = abs(estimate - truth) if estimate is not None else None
                recovery = None
            else:
                ratio = selected.get(str(anchor))
                recovery = float(ratio) ** 2 / anchor_mu if ratio is not None else None
                estimate = recovery
                covered = None
                error = abs(recovery - truth) if recovery is not None else None
            episodes.append(
                {
                    "rule": row["rule"],
                    "target": row["target"],
                    "direction": row["direction"],
                    "seed": row["seed"],
                    "detector": detector,
                    "truth": truth,
                    "estimate": estimate,
                    "abs_error": error,
                    "covered": covered,
                    "anchor_selected": str(anchor) in selected,
                    "n_selected_neighbors": len(selected),
                    "safety_violation": row["observable"]["probe"]["non_target_safety_violation"],
                    "structural_collapse": row["observable"]["probe"]["structural_collapse"],
                }
            )
    return pd.DataFrame(episodes)


def paired_seed_level_tests(episodes: pd.DataFrame) -> pd.DataFrame:
    probe_level = (
        episodes.groupby(["rule", "target", "direction", "seed", "detector"])
        .agg(abs_error=("abs_error", "mean"), dropout_rate=("dropout", "mean"))
        .reset_index()
    )
    rows = []
    for (rule, target, extraction_direction), group in probe_level.groupby(["rule", "target", "direction"]):
        wide = group.pivot(index="seed", columns="detector", values="abs_error")
        dropout = group.pivot(index="seed", columns="detector", values="dropout_rate")
        for detector in DETECTORS:
            if detector == "speed":
                continue
            differences = (wide[detector] - wide["speed"]).dropna().to_numpy()
            if not len(differences):
                continue
            rng = np.random.default_rng(0)
            boot = differences[rng.integers(0, len(differences), size=(10000, len(differences)))].mean(axis=1)
            p_value = float(stats.wilcoxon(differences, alternative="two-sided", zero_method="wilcox").pvalue)
            rows.append(
                {
                    "rule": rule,
                    "target": target,
                    "extraction_direction": extraction_direction,
                    "detector": detector,
                    "baseline": "speed",
                    "pairing_unit": "seed_mean_neighbor_error",
                    "n_pairs": len(differences),
                    "mean_abs_error_difference": float(differences.mean()),
                    "ci_low": float(np.quantile(boot, 0.025)),
                    "ci_high": float(np.quantile(boot, 0.975)),
                    "dropout_rate": float(dropout[detector].mean()),
                    "p_value": p_value,
                }
            )
    result = pd.DataFrame(rows)
    result["p_holm"] = holm_adjust(result["p_value"])
    result["comparison_direction"] = np.where(
        result["p_holm"] >= 0.05,
        "inconclusive",
        np.where(result["mean_abs_error_difference"] < 0, "improvement", "degradation"),
    )
    return result


def paired_neighbor_level_secondary(episodes: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (rule, target, extraction_direction), group in episodes.groupby(["rule", "target", "direction"]):
        wide = group.pivot(index=["seed", "neighbor"], columns="detector", values="abs_error")
        for detector in DETECTORS:
            if detector == "speed":
                continue
            differences = (wide[detector] - wide["speed"]).dropna().to_numpy()
            if not len(differences):
                continue
            p_value = float(stats.wilcoxon(differences, alternative="two-sided", zero_method="wilcox").pvalue)
            rows.append(
                {
                    "rule": rule,
                    "target": target,
                    "extraction_direction": extraction_direction,
                    "detector": detector,
                    "baseline": "speed",
                    "pairing_unit": "neighbor_episode_secondary",
                    "n_pairs": len(differences),
                    "mean_abs_error_difference": float(differences.mean()),
                    "p_value": p_value,
                }
            )
    result = pd.DataFrame(rows)
    result["p_holm"] = holm_adjust(result["p_value"])
    result["comparison_direction"] = np.where(
        result["p_holm"] >= 0.05,
        "inconclusive",
        np.where(result["mean_abs_error_difference"] < 0, "improvement", "degradation"),
    )
    return result


def main() -> int:
    input_path = ROOT / "results" / "phase5_contact_generalization.jsonl.gz"
    rows = read_rows(input_path)
    neighbors = build_neighbor_episodes(rows)
    targets = build_target_episodes(rows)
    paired = paired_seed_level_tests(neighbors)
    paired_neighbor = paired_neighbor_level_secondary(neighbors)
    output_dir = ROOT / "results" / "phase5_analysis"
    output_dir.mkdir(parents=True, exist_ok=True)
    neighbors.to_csv(output_dir / "neighbor_episodes.csv", index=False)
    targets.to_csv(output_dir / "target_episodes.csv", index=False)
    paired.to_csv(output_dir / "paired_detector_gain.csv", index=False)
    paired_neighbor.to_csv(output_dir / "paired_neighbor_level_secondary.csv", index=False)
    detector_summary = (
        neighbors.groupby(["rule", "target", "direction", "detector"])
        .agg(
            n_episodes=("abs_error", "size"),
            mae=("abs_error", "mean"),
            dropout_rate=("dropout", "mean"),
        )
        .reset_index()
    )
    target_summary = (
        targets.groupby(["rule", "target", "direction", "detector"])
        .agg(
            n=("seed", "size"),
            target_mae=("abs_error", "mean"),
            coverage=("covered", "mean"),
            anchor_selection_rate=("anchor_selected", "mean"),
            mean_selected_neighbors=("n_selected_neighbors", "mean"),
            safety_rate=("safety_violation", "mean"),
            collapse_rate=("structural_collapse", "mean"),
        )
        .reset_index()
    )
    detector_summary.to_csv(output_dir / "detector_summary.csv", index=False)
    target_summary.to_csv(output_dir / "target_summary.csv", index=False)
    direction = paired.groupby("comparison_direction").size().rename("n").reset_index()
    direction.to_csv(output_dir / "direction_summary.csv", index=False)
    report = (
        detector_summary.to_string(index=False)
        + "\n\ntarget summary\n"
        + target_summary.to_string(index=False)
        + "\n\npaired detector gain (primary: seed-level mean neighbor error)\n"
        + paired.to_string(index=False)
        + "\n\nneighbor-level secondary sensitivity\n"
        + paired_neighbor.to_string(index=False)
        + "\n\ndirection summary\n"
        + direction.to_string(index=False)
    )
    (ROOT / "results" / "phase5_analysis_report.txt").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
