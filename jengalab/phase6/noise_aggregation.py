"""Positive force-noise injection, contact dropout, and robust aggregation."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


AGGREGATORS = ("max", "top3_mean", "top5_median", "q95", "stable5_max")


@dataclass
class AggregationResult:
    values: dict[int, float] = field(default_factory=dict)
    counts: dict[int, int] = field(default_factory=dict)
    observed_counts: dict[int, int] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "values": {str(key): float(value) for key, value in sorted(self.values.items())},
            "counts": {str(key): int(value) for key, value in sorted(self.counts.items())},
            "observed_counts": {str(key): int(value) for key, value in sorted(self.observed_counts.items())},
        }


def lognormal_multipliers(rng: np.random.Generator, shape: tuple[int, ...], cv: float) -> np.ndarray:
    if cv == 0:
        return np.ones(shape, dtype=float)
    sigma = float(np.sqrt(np.log1p(cv * cv)))
    return np.exp(rng.normal(-0.5 * sigma * sigma, sigma, size=shape))


def _stable5_max(values: np.ndarray) -> tuple[float | None, int]:
    if len(values) < 5:
        return None, 0
    windows = np.lib.stride_tricks.sliding_window_view(values, 5)
    means = windows.mean(axis=1)
    stds = windows.std(axis=1)
    cv = np.divide(stds, means, out=np.full_like(means, np.inf), where=means > 1e-12)
    selected = values[4:][cv <= 0.01]
    return (float(selected.max()), int(len(selected))) if len(selected) else (None, 0)


def aggregate_noisy_trace(
    neighbors: np.ndarray,
    tangent_1: np.ndarray,
    tangent_2: np.ndarray,
    normal_force: np.ndarray,
    slip_speed: np.ndarray,
    force_cv: float,
    dropout_rate: float,
    rng: np.random.Generator,
    slip_speed_threshold: float = 1e-5,
) -> dict[str, AggregationResult]:
    neighbors = np.asarray(neighbors, dtype=int)
    tangent_1 = np.asarray(tangent_1, dtype=float)
    tangent_2 = np.asarray(tangent_2, dtype=float)
    normal_force = np.asarray(normal_force, dtype=float)
    slip_speed = np.asarray(slip_speed, dtype=float)
    if not (len(neighbors) == len(tangent_1) == len(tangent_2) == len(normal_force) == len(slip_speed)):
        raise ValueError("trace arrays must have equal length")
    if force_cv < 0 or not 0 <= dropout_rate < 1:
        raise ValueError("invalid noise or dropout rate")
    multipliers = lognormal_multipliers(rng, (len(neighbors), 3), force_cv)
    noisy_ratio = (
        np.abs(tangent_1 * multipliers[:, 0]) + np.abs(tangent_2 * multipliers[:, 1])
    ) / (normal_force * multipliers[:, 2])
    keep = rng.random(len(neighbors)) >= dropout_rate
    results = {name: AggregationResult() for name in AGGREGATORS}
    for neighbor in np.unique(neighbors):
        mask = (neighbors == neighbor) & keep & (slip_speed >= slip_speed_threshold)
        values = noisy_ratio[mask]
        if not len(values):
            continue
        results["max"].values[int(neighbor)] = float(np.max(values))
        results["max"].counts[int(neighbor)] = len(values)
        results["max"].observed_counts[int(neighbor)] = int(np.count_nonzero(neighbors == neighbor))
        sorted_values = np.sort(values)
        top3 = sorted_values[-3:]
        top5 = sorted_values[-5:]
        results["top3_mean"].values[int(neighbor)] = float(np.mean(top3))
        results["top3_mean"].counts[int(neighbor)] = len(values)
        results["top3_mean"].observed_counts[int(neighbor)] = int(np.count_nonzero(neighbors == neighbor))
        results["top5_median"].values[int(neighbor)] = float(np.median(top5))
        results["top5_median"].counts[int(neighbor)] = len(values)
        results["top5_median"].observed_counts[int(neighbor)] = int(np.count_nonzero(neighbors == neighbor))
        results["q95"].values[int(neighbor)] = float(np.quantile(values, 0.95))
        results["q95"].counts[int(neighbor)] = len(values)
        results["q95"].observed_counts[int(neighbor)] = int(np.count_nonzero(neighbors == neighbor))
        stable, stable_count = _stable5_max(values)
        if stable is not None:
            results["stable5_max"].values[int(neighbor)] = stable
            results["stable5_max"].counts[int(neighbor)] = stable_count
            results["stable5_max"].observed_counts[int(neighbor)] = int(np.count_nonzero(neighbors == neighbor))
    return results
