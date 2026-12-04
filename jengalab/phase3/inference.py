"""Contact-resolved friction inference under MuJoCo mixing rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

import numpy as np


@dataclass(frozen=True)
class PosteriorSummary:
    mean: float
    std: float
    ci_low: float
    ci_high: float
    log_score: float | None


def mixed_friction(rule: str, mu_a: np.ndarray | float, mu_b: np.ndarray | float) -> np.ndarray:
    if rule == "max":
        return np.maximum(mu_a, mu_b)
    if rule == "min":
        return np.minimum(mu_a, mu_b)
    if rule == "geometric":
        return np.sqrt(np.asarray(mu_a) * np.asarray(mu_b))
    raise ValueError(f"Unknown mixing rule: {rule}")


def _normalize(weights: np.ndarray) -> np.ndarray:
    total = float(weights.sum())
    if total <= 1e-15:
        return np.ones_like(weights) / len(weights)
    return weights / total


def _summary(grid: np.ndarray, posterior: np.ndarray, truth: float | None) -> PosteriorSummary:
    mean = float(np.dot(grid, posterior))
    variance = float(np.dot((grid - mean) ** 2, posterior))
    cdf = np.cumsum(posterior)
    low = float(grid[np.searchsorted(cdf, 0.025)])
    high = float(grid[min(np.searchsorted(cdf, 0.975), len(grid) - 1)])
    log_score = None
    if truth is not None:
        density = float(np.interp(truth, grid, posterior))
        log_score = float(np.log(max(density, 1e-15)))
    return PosteriorSummary(mean, float(np.sqrt(variance)), low, high, log_score)


def aggregate_direct_posterior(
    ratio: float | None,
    grid: np.ndarray,
    prior: np.ndarray,
    sigma: float = 0.05,
    truth: float | None = None,
) -> PosteriorSummary:
    if ratio is None:
        return _summary(grid, _normalize(prior.copy()), truth)
    likelihood = np.exp(-0.5 * ((ratio - grid) / sigma) ** 2)
    return _summary(grid, _normalize(prior * likelihood), truth)


class PairwiseFrictionPosterior:
    """Marginalize unknown neighbor friction under a pairwise mixing rule."""

    def __init__(self, grid: np.ndarray, prior: np.ndarray, sigma: float = 0.05):
        self.grid = np.asarray(grid, dtype=float)
        self.prior = _normalize(np.asarray(prior, dtype=float))
        self.sigma = float(sigma)

    def _posterior(self, observations: Iterable[Mapping[str, float]], rule: str) -> np.ndarray:
        deduplicated: dict[int, float] = {}
        for observation in observations:
            other = int(observation["other_block"])
            ratio = float(observation["observed_ratio"])
            deduplicated[other] = max(deduplicated.get(other, -np.inf), ratio)
        posterior = self.prior.copy()
        for ratio in deduplicated.values():
            neighbor = self.grid[:, None]
            target = self.grid[None, :]
            expected = mixed_friction(rule, target, neighbor)
            likelihood = np.exp(-0.5 * ((ratio - expected) / self.sigma) ** 2)
            marginalized = likelihood @ self.prior
            posterior *= marginalized
        return _normalize(posterior)

    def update(self, observations: Iterable[Mapping[str, float]], rule: str) -> PosteriorSummary:
        return _summary(self.grid, self._posterior(observations, rule), None)

    def infer(self, observations: Iterable[Mapping[str, float]], rule: str, truth: float | None = None) -> PosteriorSummary:
        return _summary(self.grid, self._posterior(observations, rule), truth)
