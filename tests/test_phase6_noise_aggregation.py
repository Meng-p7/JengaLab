from __future__ import annotations

import numpy as np

from jengalab.phase6.noise_aggregation import aggregate_noisy_trace, lognormal_multipliers


def _arrays(values: np.ndarray):
    n = len(values)
    return (
        np.zeros(n, dtype=int),
        values.copy(),
        np.zeros(n, dtype=float),
        np.ones(n, dtype=float),
        np.ones(n, dtype=float),
    )


def test_lognormal_multipliers_are_positive_and_mean_one():
    rng = np.random.default_rng(1)
    values = lognormal_multipliers(rng, (200000,), 0.1)
    assert np.all(values > 0)
    assert np.isclose(values.mean(), 1.0, atol=0.01)


def test_zero_noise_and_dropout_reproduces_max():
    values = np.array([0.1, 0.4, 0.2, 0.5])
    result = aggregate_noisy_trace(*_arrays(values), 0.0, 0.0, np.random.default_rng(2))
    assert np.isclose(result["max"].values[0], 0.5)
    assert result["max"].counts[0] == 4


def test_robust_aggregators_match_direct_definitions():
    values = np.array([0.1, 0.4, 0.2, 0.5, 0.3])
    result = aggregate_noisy_trace(*_arrays(values), 0.0, 0.0, np.random.default_rng(3))
    assert np.isclose(result["top3_mean"].values[0], np.mean([0.5, 0.4, 0.3]))
    assert np.isclose(result["top5_median"].values[0], 0.3)
    assert np.isclose(result["q95"].values[0], np.quantile(values, 0.95))


def test_dropout_reduces_observed_counts():
    values = np.ones(1000)
    result = aggregate_noisy_trace(*_arrays(values), 0.0, 0.5, np.random.default_rng(4))
    assert 400 < result["max"].counts[0] < 600
    assert result["max"].observed_counts[0] == 1000


def test_stable5_max_selects_constant_series():
    values = np.full(10, 0.5)
    result = aggregate_noisy_trace(*_arrays(values), 0.0, 0.0, np.random.default_rng(5))
    assert np.isclose(result["stable5_max"].values[0], 0.5)
    assert result["stable5_max"].counts[0] == 6
