from __future__ import annotations

import numpy as np

from jengalab.phase3.inference import PairwiseFrictionPosterior, aggregate_direct_posterior


def grid_and_prior():
    grid = np.linspace(0.05, 1.0, 191)
    return grid, np.ones_like(grid)


def test_aggregate_direct_treats_ratio_as_target_friction():
    grid, prior = grid_and_prior()
    summary = aggregate_direct_posterior(0.7, grid, prior, truth=0.7)
    assert np.isclose(summary.mean, 0.7)
    assert summary.ci_low <= 0.7 <= summary.ci_high


def test_max_rule_masks_low_target_friction():
    grid, prior = grid_and_prior()
    observations = [{"other_block": 10, "observed_ratio": 0.8}]
    summary = PairwiseFrictionPosterior(grid, prior).infer(observations, "max", truth=0.2)
    assert summary.mean > 0.5
    assert summary.ci_low <= 0.2 <= summary.ci_high


def test_geometric_rule_retains_product_information():
    grid, prior = grid_and_prior()
    observations = [{"other_block": 10, "observed_ratio": 0.4}]
    summary = PairwiseFrictionPosterior(grid, prior).infer(observations, "geometric", truth=0.2)
    assert 0.2 < summary.mean < 0.5


def test_repeated_neighbor_contacts_are_deduplicated():
    grid, prior = grid_and_prior()
    observations = [
        {"other_block": 10, "observed_ratio": 0.45},
        {"other_block": 10, "observed_ratio": 0.45},
    ]
    posterior = PairwiseFrictionPosterior(grid, prior)
    first = posterior.infer(observations, "geometric")
    second = posterior.infer(observations[:1], "geometric")
    assert first.mean == second.mean
