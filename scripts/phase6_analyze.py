"""Analyze Phase-6 force-noise and contact-dropout experiments."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.analysis import holm_adjust
from jengalab.phase6.noise_aggregation import AGGREGATORS


def summarize(frame: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    return (
        frame.groupby(keys)
        .agg(
            n=("seed", "size"),
            mean_neighbor_abs_error=("mean_neighbor_abs_error", "mean"),
            observed_dropout_rate=("observed_dropout_rate", "mean"),
            target_mae=("target_mae", "mean"),
            coverage=("coverage", "mean"),
            mean_excess=("mean_excess", "mean"),
            anchor_selection_rate=("anchor_selection_rate", "mean"),
            safety_rate=("safety_violation", "mean"),
            collapse_rate=("structural_collapse", "mean"),
        )
        .reset_index()
    )


def paired_seed_tests(seed: pd.DataFrame) -> pd.DataFrame:
    confirmatory = seed.loc[seed["split"] == "confirmatory"].copy()
    averaged = (
        confirmatory.groupby(["seed", "force_cv", "dropout_rate", "aggregator"])
        .agg(
            mean_neighbor_abs_error=("mean_neighbor_abs_error", "mean"),
            observed_dropout_rate=("observed_dropout_rate", "mean"),
        )
        .reset_index()
    )
    rows = []
    for (force_cv, dropout_rate), group in averaged.groupby(["force_cv", "dropout_rate"]):
        wide = group.pivot(index="seed", columns="aggregator", values="mean_neighbor_abs_error")
        dropout = group.pivot(index="seed", columns="aggregator", values="observed_dropout_rate")
        for aggregator in AGGREGATORS:
            if aggregator == "max":
                continue
            differences = (wide[aggregator] - wide["max"]).dropna().to_numpy()
            if not len(differences):
                continue
            rng = np.random.default_rng(0)
            boot = differences[rng.integers(0, len(differences), size=(10000, len(differences)))].mean(axis=1)
            p_value = float(stats.wilcoxon(differences, alternative="two-sided", zero_method="wilcox").pvalue)
            rows.append(
                {
                    "force_cv": force_cv,
                    "dropout_rate": dropout_rate,
                    "aggregator": aggregator,
                    "baseline": "max",
                    "pairing_unit": "seed_mean_across_configs",
                    "n_pairs": len(differences),
                    "mean_abs_error_difference": float(differences.mean()),
                    "ci_low": float(np.quantile(boot, 0.025)),
                    "ci_high": float(np.quantile(boot, 0.975)),
                    "observed_dropout_rate": float(dropout[aggregator].mean()),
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
    input_dir = ROOT / "results" / "phase6_noise"
    seed = pd.read_csv(input_dir / "seed_summary.csv")
    neighbors = pd.read_csv(input_dir / "neighbor_summary.csv.gz")
    targets = pd.read_csv(input_dir / "target_trials.csv.gz")
    output_dir = ROOT / "results" / "phase6_analysis"
    output_dir.mkdir(parents=True, exist_ok=True)
    condition = summarize(seed, ["split", "force_cv", "dropout_rate", "aggregator"])
    config = summarize(seed, ["split", "rule", "target", "direction", "force_cv", "dropout_rate", "aggregator"])
    paired = paired_seed_tests(seed)
    condition.to_csv(output_dir / "condition_summary.csv", index=False)
    config.to_csv(output_dir / "config_summary.csv", index=False)
    paired.to_csv(output_dir / "paired_seed_tests.csv", index=False)
    direction = paired.groupby("comparison_direction").size().rename("n").reset_index()
    direction.to_csv(output_dir / "direction_summary.csv", index=False)
    report = (
        condition.to_string(index=False)
        + "\n\nconfig summary\n"
        + config.to_string(index=False)
        + "\n\npaired seed tests\n"
        + paired.to_string(index=False)
        + "\n\ndirection summary\n"
        + direction.to_string(index=False)
    )
    (ROOT / "results" / "phase6_analysis_report.txt").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
