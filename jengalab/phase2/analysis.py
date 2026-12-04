"""Phase-2 statistics with Wilson intervals and pre-registered Holm families."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import pandas as pd
from scipy import stats


class Phase2AnalysisError(ValueError):
    pass


def _wilson(successes: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    if n <= 0:
        return math.nan, math.nan
    if not 0 < confidence < 1:
        raise Phase2AnalysisError("confidence must be between 0 and 1")
    z = float(stats.norm.ppf(0.5 + confidence / 2.0))
    p = successes / n
    denominator = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denominator
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def load_results(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix.lower() == ".jsonl":
        records = []
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise Phase2AnalysisError(f"Invalid JSON on line {line_number}: {exc.msg}") from exc
                records.append(record)
        frame = pd.DataFrame.from_records(records)
    elif path.suffix.lower() == ".csv":
        frame = pd.read_csv(path)
    else:
        raise Phase2AnalysisError("Input must be .jsonl or .csv")
    required = {"scenario_id", "algorithm", "success"}
    missing = required - set(frame.columns)
    if missing:
        raise Phase2AnalysisError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise Phase2AnalysisError("Results contain no episodes")
    if frame.duplicated(["scenario_id", "algorithm"]).any():
        raise Phase2AnalysisError("Duplicate scenario/algorithm rows")
    for column in ("success", "safety_violation", "structural_collapse"):
        if column in frame:
            frame[column] = frame[column].astype(bool)
    return frame


def summarize(
    frame: pd.DataFrame,
    group_by: str | Sequence[str] = ("algorithm",),
    confidence: float = 0.95,
) -> pd.DataFrame:
    columns = [group_by] if isinstance(group_by, str) else list(group_by)
    rows = []
    for keys, group in frame.groupby(columns, dropna=False, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(columns, keys))
        row["n_episodes"] = int(len(group))
        for metric in ("success", "safety_violation", "structural_collapse"):
            if metric not in group:
                continue
            successes = int(group[metric].sum())
            low, high = _wilson(successes, len(group), confidence)
            row[f"{metric}_count"] = successes
            row[f"{metric}_rate"] = successes / len(group)
            row[f"{metric}_ci_low"] = low
            row[f"{metric}_ci_high"] = high
        if "success" in row and "safety_violation_rate" in row:
            row["risk_adjusted_utility"] = row["success_rate"] - row["safety_violation_rate"]
        for metric in ("probe_count", "wall_time", "target_clearance", "non_target_max_displacement"):
            if metric in group:
                values = pd.to_numeric(group[metric], errors="coerce").dropna()
                if len(values):
                    row[f"{metric}_mean"] = float(values.mean())
                    row[f"{metric}_median"] = float(values.median())
                    row[f"{metric}_p95"] = float(values.quantile(0.95))
        rows.append(row)
    return pd.DataFrame(rows)


def _exact_or_mc_p(differences: np.ndarray, random_state: int = 0) -> tuple[float, str]:
    n = len(differences)
    observed = abs(float(differences.mean()))
    if n <= 16:
        signs = ((np.arange(1 << n, dtype=np.uint32)[:, None] >> np.arange(n)) & 1) * 2 - 1
        statistics = np.abs(signs @ differences / n)
        tolerance = np.finfo(float).eps * max(1.0, observed) * 16
        return float(np.mean(statistics >= observed - tolerance)), "exact_sign_flip"
    result = stats.permutation_test(
        (differences,),
        statistic=np.mean,
        permutation_type="samples",
        n_resamples=10000,
        alternative="two-sided",
        random_state=random_state,
    )
    return float(result.pvalue), "monte_carlo_sign_flip"


def _paired_bootstrap(differences: np.ndarray, random_state: int = 0, n_bootstrap: int = 10000) -> tuple[float, float]:
    if len(differences) == 0:
        return math.nan, math.nan
    rng = np.random.default_rng(random_state)
    indices = rng.integers(0, len(differences), size=(n_bootstrap, len(differences)))
    means = differences[indices].mean(axis=1)
    return tuple(float(value) for value in np.quantile(means, [0.025, 0.975]))


def holm_adjust(pvalues: Iterable[float]) -> np.ndarray:
    pvalues = np.asarray(list(pvalues), dtype=float)
    if not len(pvalues):
        return pvalues
    order = np.argsort(pvalues)
    adjusted = np.empty_like(pvalues)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(pvalues) - rank) * pvalues[index])
        adjusted[index] = min(1.0, running)
    return adjusted


def compare_to_baseline(
    frame: pd.DataFrame,
    baseline: str,
    metrics: Sequence[str] = ("success", "structural_collapse"),
    random_state: int = 0,
    alpha: float = 0.05,
) -> pd.DataFrame:
    if baseline not in set(frame["algorithm"]):
        raise Phase2AnalysisError(f"Baseline not found: {baseline}")
    base = frame.loc[frame["algorithm"] == baseline]
    rows = []
    for algorithm in sorted(set(frame["algorithm"]) - {baseline}):
        candidate = frame.loc[frame["algorithm"] == algorithm]
        paired = base.merge(candidate, on="scenario_id", suffixes=("_baseline", "_candidate"), validate="one_to_one")
        for metric in metrics:
            if metric not in frame:
                continue
            left = paired[f"{metric}_baseline"].astype(float).to_numpy()
            right = paired[f"{metric}_candidate"].astype(float).to_numpy()
            differences = right - left
            if len(differences) == 0:
                rows.append({"algorithm": algorithm, "baseline": baseline, "metric": metric, "n_pairs": 0})
                continue
            low, high = _paired_bootstrap(differences, random_state)
            if metric in {"success", "safety_violation", "structural_collapse"}:
                p_value, p_type = _exact_or_mc_p(differences, random_state)
                test = "paired_permutation"
            else:
                if np.allclose(differences, 0):
                    p_value, p_type = 1.0, "all_zero"
                else:
                    p_value = float(stats.wilcoxon(differences, alternative="two-sided", zero_method="wilcox").pvalue)
                    p_type = "wilcoxon"
                test = "wilcoxon_signed_rank"
            rows.append(
                {
                    "algorithm": algorithm,
                    "baseline": baseline,
                    "metric": metric,
                    "n_pairs": int(len(differences)),
                    "baseline_mean": float(left.mean()),
                    "candidate_mean": float(right.mean()),
                    "mean_difference": float(differences.mean()),
                    "ci_low": low,
                    "ci_high": high,
                    "test": test,
                    "p_value": p_value,
                    "p_value_type": p_type,
                    "alpha": alpha,
                }
            )
    result = pd.DataFrame(rows)
    if len(result):
        result["p_holm"] = holm_adjust(result["p_value"].fillna(1.0))
        result["status"] = np.where(
            result["p_holm"] < alpha,
            "holm_signal",
            np.where(result["p_value"] < alpha, "nominal_only", "no_signal"),
        )
    return result
