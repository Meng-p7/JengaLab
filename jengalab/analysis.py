"""Statistical analysis utilities for one-row-per-episode experiment results.

The public functions do not mutate their input frames.  Missing optional metrics
are retained as missing and excluded pairwise from the corresponding analysis.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

REQUIRED_FIELDS = ("scenario_id", "seed", "algorithm", "success")
BOOLEAN_FIELDS = ("success", "collapse")
NUMERIC_FIELDS = (
    "target_extracted",
    "target_clearance",
    "final_target_clearance",
    "non_target_max_displacement",
    "tower_height_loss",
    "max_tilt_deg",
    "extraction_time",
    "sim_time",
    "wall_time",
)
NONNEGATIVE_FIELDS = tuple(
    field for field in NUMERIC_FIELDS if field not in {"target_clearance", "final_target_clearance"}
)
MIN_INFERENCE_PAIRS = 10
EXACT_PERMUTATION_MAX_PAIRS = 16
MONTE_CARLO_PERMUTATIONS = 10_000
BOOTSTRAP_MAX_CELLS = 1_000_000


class AnalysisError(ValueError):
    """Raised when result data do not satisfy the analysis contract."""


def _as_bool(value: object, field: str, row_number: int) -> bool:
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, float, np.integer, np.floating)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes"}:
            return True
        if normalized in {"false", "0", "no"}:
            return False
    raise AnalysisError(f"Row {row_number}: {field!r} must be boolean or 0/1")


def _as_identifier(value: object, field: str, row_number: int) -> str:
    if value is None or pd.isna(value):
        raise AnalysisError(f"Row {row_number}: {field!r} is required")
    if isinstance(value, (bool, np.bool_)):
        raise AnalysisError(f"Row {row_number}: {field!r} cannot be boolean")
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        if not math.isfinite(float(value)):
            raise AnalysisError(f"Row {row_number}: {field!r} must be finite")
        return str(int(value)) if float(value).is_integer() else str(float(value))
    text = str(value).strip()
    if not text:
        raise AnalysisError(f"Row {row_number}: {field!r} cannot be blank")
    return text


def _as_seed(value: object, row_number: int) -> str:
    if value is None or pd.isna(value) or isinstance(value, (bool, np.bool_)):
        raise AnalysisError(f"Row {row_number}: 'seed' must be an integer")
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise AnalysisError(f"Row {row_number}: 'seed' must be an integer") from exc
    if not math.isfinite(number) or not number.is_integer():
        raise AnalysisError(f"Row {row_number}: 'seed' must be an integer")
    return str(int(number))


def validate_results(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize an episode frame, returning a copy.

    Required columns are scenario_id, seed, algorithm, and success.  Duplicate
    scenario/seed/algorithm triples are rejected rather than silently averaged.
    Optional metrics may be missing, but present values must be finite and
    nonnegative; target_extracted must additionally be integer-valued.
    """
    if not isinstance(frame, pd.DataFrame):
        raise AnalysisError("Results must be a pandas DataFrame")
    missing = [field for field in REQUIRED_FIELDS if field not in frame.columns]
    if missing:
        raise AnalysisError(f"Missing required columns: {', '.join(missing)}")
    if frame.empty:
        raise AnalysisError("Results contain no episodes")
    if frame.columns.duplicated().any():
        raise AnalysisError("Result columns must have unique names")

    result = frame.copy().reset_index(drop=True)
    for field in ("scenario_id", "algorithm"):
        result[field] = [
            _as_identifier(value, field, row_number)
            for row_number, value in enumerate(result[field], start=2)
        ]
    result["seed"] = [
        _as_seed(value, row_number)
        for row_number, value in enumerate(result["seed"], start=2)
    ]

    for field in BOOLEAN_FIELDS:
        if field not in result.columns:
            if field == "success":
                raise AnalysisError("Missing required column: success")
            continue
        result[field] = pd.Series(
            [
                None if pd.isna(value) else _as_bool(value, field, row_number)
                for row_number, value in enumerate(result[field], start=2)
            ],
            dtype="boolean",
        )
    if result["success"].isna().any():
        raise AnalysisError("Required column 'success' contains missing values")

    for field in NUMERIC_FIELDS:
        if field not in result.columns:
            continue
        values = pd.to_numeric(result[field], errors="coerce")
        invalid = result[field].notna() & values.isna()
        if invalid.any():
            row = int(np.flatnonzero(invalid.to_numpy())[0]) + 2
            raise AnalysisError(f"Row {row}: {field!r} must be numeric")
        present = values.dropna()
        if not np.isfinite(present.to_numpy(dtype=float)).all():
            row = int(np.flatnonzero(values.notna().to_numpy())[0]) + 2
            raise AnalysisError(f"Row {row}: {field!r} must be finite")
        if field in NONNEGATIVE_FIELDS and (present < 0).any():
            row = int(np.flatnonzero((values < 0).fillna(False).to_numpy())[0]) + 2
            raise AnalysisError(f"Row {row}: {field!r} cannot be negative")
        if field == "target_extracted" and (present % 1 != 0).any():
            raise AnalysisError("target_extracted must contain integer-valued counts")
        result[field] = values.astype(float)

    if "failure_reason" in result.columns:
        invalid = result["failure_reason"].notna() & ~result["failure_reason"].map(
            lambda value: isinstance(value, str)
        )
        if invalid.any():
            raise AnalysisError("failure_reason must contain strings or missing values")
        result["failure_reason"] = result["failure_reason"].map(
            lambda value: value.strip() if isinstance(value, str) and value.strip() else None
        )

    duplicates = result.duplicated(["scenario_id", "seed", "algorithm"], keep=False)
    if duplicates.any():
        row = int(np.flatnonzero(duplicates.to_numpy())[0]) + 2
        key = result.loc[row - 2, ["scenario_id", "seed", "algorithm"]].tolist()
        raise AnalysisError(f"Duplicate scenario/seed/algorithm episode at row {row}: {key}")
    return result


def load_results(path: str | Path) -> pd.DataFrame:
    """Load and validate a JSONL or CSV episode file."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        records = []
        with path.open("r", encoding="utf-8-sig") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise AnalysisError(f"Invalid JSON on line {line_number}: {exc.msg}") from exc
                if not isinstance(record, dict):
                    raise AnalysisError(f"JSONL line {line_number} must contain an object")
                records.append(record)
        frame = pd.DataFrame.from_records(records)
    elif suffix == ".csv":
        try:
            frame = pd.read_csv(path, encoding="utf-8-sig")
        except pd.errors.EmptyDataError as exc:
            raise AnalysisError("CSV file contains no episodes") from exc
    else:
        raise AnalysisError("Input must have a .jsonl or .csv extension")
    return validate_results(frame)


def _finite_values(values: Iterable[object], *, binary: bool = False) -> np.ndarray:
    array = np.asarray(list(values), dtype=float)
    array = array[np.isfinite(array)]
    if binary and not np.isin(array, [0.0, 1.0]).all():
        raise AnalysisError("Binary analysis requires only 0/1 values")
    return array


def _bootstrap_mean_interval(
    array: np.ndarray, confidence: float, n_bootstrap: int, random_state: int
) -> tuple[float, float]:
    rng = np.random.default_rng(random_state)
    chunk_size = max(1, BOOTSTRAP_MAX_CELLS // array.size)
    means = np.empty(n_bootstrap, dtype=float)
    for start in range(0, n_bootstrap, chunk_size):
        stop = min(start + chunk_size, n_bootstrap)
        indices = rng.integers(0, array.size, size=(stop - start, array.size))
        means[start:stop] = array[indices].mean(axis=1)
    alpha = (1.0 - confidence) / 2.0
    low, high = np.quantile(means, [alpha, 1.0 - alpha])
    return float(low), float(high)


def bootstrap_ci(
    values: Iterable[object],
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    random_state: int = 0,
) -> dict:
    """Percentile bootstrap interval for a mean (including a binary mean).

    Episodes are resampled independently.  For clustered or paired data use
    paired_bootstrap_ci instead.  Small samples still produce a numerical
    interval, but ``reliable`` is false below ten observations.
    """
    if not 0 < confidence < 1:
        raise AnalysisError("confidence must be between 0 and 1")
    if n_bootstrap < 1:
        raise AnalysisError("n_bootstrap must be positive")
    array = _finite_values(values)
    if array.size == 0:
        return {"estimate": None, "ci_low": None, "ci_high": None, "n": 0, "reliable": False}
    low, high = _bootstrap_mean_interval(array, confidence, n_bootstrap, random_state)
    return {
        "estimate": float(array.mean()),
        "ci_low": low,
        "ci_high": high,
        "n": int(array.size),
        "reliable": bool(array.size >= MIN_INFERENCE_PAIRS),
    }


def _group_columns(group_by: str | Sequence[str]) -> list[str]:
    columns = [group_by] if isinstance(group_by, str) else list(group_by)
    if not columns or any(not isinstance(column, str) or not column for column in columns):
        raise AnalysisError("group_by must contain at least one column name")
    return columns


def _check_columns(frame: pd.DataFrame, columns: Iterable[str]) -> None:
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise AnalysisError(f"Missing columns: {', '.join(missing)}")


def grouped_summaries(
    frame: pd.DataFrame,
    group_by: str | Sequence[str] = ("algorithm",),
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    random_state: int = 0,
) -> pd.DataFrame:
    """Summarize outcomes and available numeric metrics by group."""
    frame = validate_results(frame)
    columns = _group_columns(group_by)
    _check_columns(frame, columns)
    rows = []
    for keys, group in frame.groupby(columns, dropna=False, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(columns, keys))
        row["n_episodes"] = int(len(group))
        successes = int(group["success"].sum())
        row["n_successes"] = successes
        row["n_failures"] = int(len(group) - successes)
        row["success_rate"] = successes / len(group)
        interval = bootstrap_ci(
            group["success"].astype(int), confidence, n_bootstrap, random_state
        )
        row.update(
            success_ci_low=interval["ci_low"],
            success_ci_high=interval["ci_high"],
            success_ci_reliable=interval["reliable"],
        )
        if "collapse" in group:
            collapse = group["collapse"].dropna().astype(int)
            row["n_collapse_observed"] = int(len(collapse))
            row["collapse_rate"] = float(collapse.mean()) if len(collapse) else None
        for metric in NUMERIC_FIELDS:
            if metric not in group:
                continue
            values = group[metric].dropna().to_numpy(dtype=float)
            if not len(values):
                continue
            row[f"{metric}_n"] = int(len(values))
            row[f"{metric}_mean"] = float(values.mean())
            row[f"{metric}_std"] = float(values.std(ddof=1)) if len(values) > 1 else None
            row[f"{metric}_median"] = float(np.median(values))
            row[f"{metric}_q25"] = float(np.quantile(values, 0.25))
            row[f"{metric}_q75"] = float(np.quantile(values, 0.75))
            row[f"{metric}_min"] = float(values.min())
            row[f"{metric}_max"] = float(values.max())
        rows.append(row)
    return pd.DataFrame(rows)


def failure_reason_counts(
    frame: pd.DataFrame, group_by: str | Sequence[str] = ("algorithm",)
) -> pd.DataFrame:
    """Count recorded reasons among unsuccessful episodes.

    Missing reasons are reported as ``(missing)`` so failure totals reconcile.
    Successful episodes are excluded.
    """
    frame = validate_results(frame)
    columns = _group_columns(group_by)
    _check_columns(frame, columns)
    failures = frame.loc[~frame["success"]].copy()
    failures["failure_reason"] = failures.get(
        "failure_reason", pd.Series(None, index=failures.index, dtype=object)
    ).fillna("(missing)")
    failures["failure_reason"] = failures["failure_reason"].replace("", "(missing)")
    rows = []
    for keys, group in failures.groupby(columns, dropna=False, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        counts = group["failure_reason"].value_counts(dropna=False)
        for reason, count in counts.items():
            row = dict(zip(columns, keys))
            row.update(
                failure_reason=str(reason),
                count=int(count),
                n_failures=int(len(group)),
                fraction_of_failures=float(count / len(group)),
            )
            rows.append(row)
    return pd.DataFrame(
        rows, columns=columns + ["failure_reason", "count", "n_failures", "fraction_of_failures"]
    )


def paired_bootstrap_ci(
    differences: Iterable[object],
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    random_state: int = 0,
) -> dict:
    """Percentile bootstrap interval for a mean paired difference."""
    if not 0 < confidence < 1:
        raise AnalysisError("confidence must be between 0 and 1")
    if n_bootstrap < 1:
        raise AnalysisError("n_bootstrap must be positive")
    array = _finite_values(differences)
    if array.size == 0:
        return {"estimate": None, "ci_low": None, "ci_high": None, "n": 0, "reliable": False}
    low, high = _bootstrap_mean_interval(array, confidence, n_bootstrap, random_state)
    return {
        "estimate": float(array.mean()),
        "ci_low": low,
        "ci_high": high,
        "n": int(array.size),
        "reliable": bool(array.size >= MIN_INFERENCE_PAIRS),
    }


def _metric_values(group: pd.DataFrame, metric: str) -> np.ndarray:
    if metric not in group.columns:
        raise AnalysisError(f"Unknown comparison metric: {metric}")
    series = group[metric]
    if pd.api.types.is_bool_dtype(series.dtype):
        values = series.astype("Float64").to_numpy(dtype=float, na_value=np.nan)
    else:
        converted = pd.to_numeric(series, errors="coerce")
        invalid = series.notna() & converted.isna()
        if invalid.any():
            raise AnalysisError(f"Comparison metric {metric!r} must be numeric")
        values = converted.to_numpy(dtype=float)
    if not np.isfinite(values[~np.isnan(values)]).all():
        raise AnalysisError(f"Comparison metric {metric!r} must be finite")
    return values


def _paired_permutation_p(differences: np.ndarray, random_state: int) -> tuple[float, str]:
    n_pairs = len(differences)
    observed = abs(float(differences.mean()))
    if n_pairs <= EXACT_PERMUTATION_MAX_PAIRS:
        signs = (
            (np.arange(1 << n_pairs, dtype=np.uint32)[:, None] >> np.arange(n_pairs)) & 1
        ) * 2 - 1
        statistics = np.abs(signs @ differences / n_pairs)
        tolerance = np.finfo(float).eps * max(1.0, observed) * 16
        return float(np.mean(statistics >= observed - tolerance)), "exact_sign_flip"
    result = stats.permutation_test(
        (differences,),
        statistic=np.mean,
        permutation_type="samples",
        n_resamples=MONTE_CARLO_PERMUTATIONS,
        alternative="two-sided",
        random_state=random_state,
    )
    return float(result.pvalue), "monte_carlo_sign_flip"


def paired_comparisons(
    frame: pd.DataFrame,
    baseline: str,
    metrics: str | Sequence[str] = ("success",),
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    random_state: int = 0,
    alpha: float = 0.05,
) -> pd.DataFrame:
    """Compare each algorithm with a baseline on shared scenario/seed pairs.

    Binary metrics use a two-sided paired sign-flip permutation test.  Other
    metrics use a two-sided Wilcoxon signed-rank test, which assumes symmetric
    differences.  Effect intervals are paired percentile bootstraps of the mean
    difference.  P values are unadjusted exploratory results; ``status`` never
    labels a comparison statistically significant.
    """
    if not 0 < alpha < 1:
        raise AnalysisError("alpha must be between 0 and 1")
    frame = validate_results(frame)
    baseline = str(baseline)
    algorithms = set(frame["algorithm"])
    if baseline not in algorithms:
        raise AnalysisError(f"Baseline algorithm not found: {baseline}")
    metric_names = [metrics] if isinstance(metrics, str) else list(metrics)
    if not metric_names:
        raise AnalysisError("At least one comparison metric is required")
    rows = []
    base = frame.loc[frame["algorithm"] == baseline]
    for algorithm in sorted(algorithms - {baseline}):
        candidate = frame.loc[frame["algorithm"] == algorithm]
        paired = base.merge(
            candidate,
            on=["scenario_id", "seed"],
            suffixes=("_baseline", "_candidate"),
            how="inner",
            validate="one_to_one",
        )
        for metric in metric_names:
            _check_columns(frame, [metric])
            if metric in BOOLEAN_FIELDS:
                left = paired[f"{metric}_baseline"]
                right = paired[f"{metric}_candidate"]
                complete = left.notna() & right.notna()
                left = left.loc[complete].astype(int).to_numpy(dtype=float)
                right = right.loc[complete].astype(int).to_numpy(dtype=float)
                binary = True
            else:
                left = _metric_values(
                    paired.rename(columns={f"{metric}_baseline": metric}), metric
                )
                right = _metric_values(
                    paired.rename(columns={f"{metric}_candidate": metric}), metric
                )
                if len(left) != len(right):
                    raise AnalysisError(f"Metric {metric!r} must be numeric")
                complete = np.isfinite(left) & np.isfinite(right)
                left = left[complete]
                right = right[complete]
                binary = False
            differences = right - left
            interval = paired_bootstrap_ci(
                differences, confidence, n_bootstrap, random_state
            )
            row = {
                "algorithm": algorithm,
                "baseline": baseline,
                "metric": metric,
                "n_pairs": int(len(differences)),
                f"{metric}_baseline_mean": float(left.mean()) if len(left) else None,
                f"{metric}_candidate_mean": float(right.mean()) if len(right) else None,
                "mean_difference": interval["estimate"],
                "ci_low": interval["ci_low"],
                "ci_high": interval["ci_high"],
                "ci_reliable": interval["reliable"],
                "median_difference": float(np.median(differences)) if len(differences) else None,
                "test": "paired_permutation" if binary else "wilcoxon_signed_rank",
                "p_value": None,
                "p_value_type": "not_run",
                "alpha": alpha,
                "status": "not_testable",
                "caveats": [],
            }
            caveats = row["caveats"]
            if not len(differences):
                caveats.append("No shared scenario/seed pairs with complete metric values.")
                row["status"] = "not_testable"
            elif len(differences) < MIN_INFERENCE_PAIRS:
                caveats.append(
                    f"Fewer than {MIN_INFERENCE_PAIRS} complete pairs; do not infer significance."
                )
                row["status"] = "underpowered"
            if len(differences):
                if binary:
                    p_value, p_type = _paired_permutation_p(differences, random_state)
                    row.update(p_value=p_value, p_value_type=p_type)
                elif np.allclose(differences, 0):
                    row.update(p_value=1.0, p_value_type="all_differences_zero")
                else:
                    p_value = float(
                        stats.wilcoxon(
                            differences, alternative="two-sided", zero_method="wilcox"
                        ).pvalue
                    )
                    row.update(p_value=p_value, p_value_type="scipy_auto")
                    caveats.append("Wilcoxon assumes symmetric paired differences.")
            if row["p_value"] is not None and len(differences) >= MIN_INFERENCE_PAIRS:
                row["status"] = (
                    "nominal_signal" if row["p_value"] < alpha else "no_nominal_signal"
                )
            caveats.append("Unadjusted exploratory p value; no multiplicity correction.")
            caveats.append("Pairs are assumed independent; repeated scenarios may require clustering.")
            row["caveats"] = " ".join(caveats)
            rows.append(row)
    return pd.DataFrame(rows)


def _save_figure(
    figure: plt.Figure, output_dir: str | Path, stem: str, formats: Sequence[str]
) -> list[Path]:
    if not formats:
        raise AnalysisError("At least one figure format is required")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for figure_format in formats:
        normalized = figure_format.lower().lstrip(".")
        if normalized not in {"png", "svg"}:
            raise AnalysisError(f"Unsupported figure format: {figure_format}")
        path = output_dir / f"{stem}.{normalized}"
        figure.savefig(path, format=normalized, bbox_inches="tight", dpi=180)
        paths.append(path)
    plt.close(figure)
    return paths


def plot_success_rates(
    frame: pd.DataFrame,
    output_dir: str | Path,
    group_by: str | Sequence[str] = ("algorithm",),
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    random_state: int = 0,
    formats: Sequence[str] = ("png", "svg"),
) -> list[Path]:
    """Plot grouped success rates with percentile bootstrap intervals."""
    summary = grouped_summaries(frame, group_by, confidence, n_bootstrap, random_state)
    summary = summary.sort_values("success_rate", ascending=False).reset_index(drop=True)
    columns = _group_columns(group_by)
    labels = summary[columns].astype(str).agg(" / ".join, axis=1)
    rates = summary["success_rate"].to_numpy(dtype=float)
    lower = rates - summary["success_ci_low"].to_numpy(dtype=float)
    upper = summary["success_ci_high"].to_numpy(dtype=float) - rates
    fig, ax = plt.subplots(figsize=(max(6, len(summary) * 0.8), 4.8))
    positions = np.arange(len(summary))
    ax.errorbar(
        positions,
        rates,
        yerr=np.vstack([lower, upper]),
        fmt="o",
        capsize=5,
        color="tab:blue",
    )
    ax.set_xticks(positions, labels, rotation=20, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Success rate")
    ax.set_xlabel(" / ".join(columns))
    ax.set_title(f"Success rate with {confidence:.0%} bootstrap CI (episode-level)")
    ax.grid(axis="y", alpha=0.25)
    return _save_figure(fig, output_dir, "success_rates", formats)


def plot_distributions(
    frame: pd.DataFrame,
    output_dir: str | Path,
    group_by: str | Sequence[str] = ("algorithm",),
    formats: Sequence[str] = ("png", "svg"),
) -> list[Path]:
    """Plot displacement and height-loss distributions when columns exist."""
    frame = validate_results(frame)
    columns = _group_columns(group_by)
    _check_columns(frame, columns)
    metrics = [
        metric
        for metric in ("non_target_max_displacement", "tower_height_loss")
        if metric in frame.columns and frame[metric].notna().any()
    ]
    if not metrics:
        return []
    labels = {
        "non_target_max_displacement": "Non-target max displacement",
        "tower_height_loss": "Tower height loss",
    }
    group_field = columns[0] if len(columns) == 1 else columns
    group_keys = list(frame.groupby(group_field, dropna=False, sort=True).groups)
    group_labels = [
        " / ".join(map(str, key if isinstance(key, tuple) else (key,))) for key in group_keys
    ]
    data = []
    for metric in metrics:
        metric_data = []
        for key in group_keys:
            selector = np.ones(len(frame), dtype=bool)
            if not isinstance(key, tuple):
                key = (key,)
            for column, value in zip(columns, key):
                selector &= (frame[column].isna() if pd.isna(value) else frame[column].eq(value)).to_numpy()
            metric_data.append(frame.loc[selector, metric].dropna().to_numpy(dtype=float))
        data.append(metric_data)
    fig, axes = plt.subplots(1, len(metrics), figsize=(7 * len(metrics), 5), squeeze=False)
    for ax, metric, metric_data in zip(axes[0], metrics, data):
        ax.boxplot(metric_data, tick_labels=group_labels, showfliers=True)
        ax.set_title(labels[metric])
        ax.set_ylabel("Recorded value (input units)")
        ax.tick_params(axis="x", labelrotation=20)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Observed distributions; missing values excluded per metric")
    fig.tight_layout()
    return _save_figure(fig, output_dir, "outcome_distributions", formats)


def plot_runtime_scaling(
    frame: pd.DataFrame,
    output_dir: str | Path,
    x_metric: str = "sim_time",
    y_metric: str = "wall_time",
    group_by: str | Sequence[str] = ("algorithm",),
    formats: Sequence[str] = ("png", "svg"),
) -> list[Path]:
    """Plot positive runtime pairs and descriptive log-log linear fits."""
    frame = validate_results(frame)
    _check_columns(frame, [x_metric, y_metric])
    columns = _group_columns(group_by)
    _check_columns(frame, columns)
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    plotted = False
    for keys, group in frame.groupby(columns, dropna=False, sort=True):
        values = group[[x_metric, y_metric]].dropna()
        values = values.loc[(values[x_metric] > 0) & (values[y_metric] > 0)]
        if values.empty:
            continue
        x = values[x_metric].to_numpy(dtype=float)
        y = values[y_metric].to_numpy(dtype=float)
        label = " / ".join(map(str, keys if isinstance(keys, tuple) else (keys,)))
        ax.scatter(x, y, s=28, alpha=0.7, label=label)
        if len(values) >= 2 and np.ptp(np.log(x)) > 0:
            slope, intercept = np.polyfit(np.log(x), np.log(y), 1)
            grid = np.geomspace(x.min(), x.max(), 100)
            ax.plot(grid, np.exp(intercept) * grid**slope, linestyle="--", alpha=0.7)
        plotted = True
    if not plotted:
        plt.close(fig)
        return []
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel(x_metric)
    ax.set_ylabel(y_metric)
    ax.set_title("Runtime scaling (positive observations; descriptive log-log fits)")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend(title=" / ".join(columns), fontsize="small")
    return _save_figure(fig, output_dir, "runtime_scaling", formats)


def plot_results(
    frame: pd.DataFrame,
    output_dir: str | Path,
    group_by: str | Sequence[str] = ("algorithm",),
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    random_state: int = 0,
    formats: Sequence[str] = ("png", "svg"),
) -> list[Path]:
    """Create all available figures and return their paths."""
    frame = validate_results(frame)
    paths = plot_success_rates(frame, output_dir, group_by, confidence, n_bootstrap, random_state, formats)
    paths.extend(plot_distributions(frame, output_dir, group_by, formats))
    if {"sim_time", "wall_time"}.issubset(frame.columns):
        paths.extend(plot_runtime_scaling(frame, output_dir, group_by=group_by, formats=formats))
    return paths
