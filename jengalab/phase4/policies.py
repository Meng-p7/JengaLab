"""Same-block decision policies under partial friction identification."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from jengalab.phase3.inference import PairwiseFrictionPosterior
from jengalab.phase4.contact_probe import ContactProbeResult


@dataclass(frozen=True)
class ExtractionDecision:
    extract: bool
    reason: str
    posterior_mean: float | None = None
    posterior_upper: float | None = None


class SameBlockDecisionPolicy:
    def __init__(self, grid_size: int = 191, sigma: float = 0.05):
        self.grid = np.linspace(0.05, 1.0, grid_size)
        self.prior = np.ones_like(self.grid)
        self.sigma = float(sigma)

    def decide(self, probe: ContactProbeResult, threshold: float) -> ExtractionDecision:
        raise NotImplementedError


class NoProbePolicy(SameBlockDecisionPolicy):
    def decide(self, probe: ContactProbeResult, threshold: float) -> ExtractionDecision:
        del probe, threshold
        return ExtractionDecision(True, "no_probe")


class SameBlockMeanPolicy(SameBlockDecisionPolicy):
    def decide(self, probe: ContactProbeResult, threshold: float) -> ExtractionDecision:
        observations = [
            {
                "other_block": contact.other_block,
                "observed_ratio": contact.observed_ratio,
            }
            for contact in probe.contacts
        ]
        posterior = PairwiseFrictionPosterior(self.grid, self.prior, self.sigma)
        summary = posterior.infer(observations, "max")
        if probe.structural_collapse or probe.non_target_safety_violation:
            return ExtractionDecision(False, "probe_failure", summary.mean, summary.ci_high)
        return ExtractionDecision(
            summary.mean <= threshold,
            "posterior_mean",
            summary.mean,
            summary.ci_high,
        )


class SameBlockUpperBoundPolicy(SameBlockDecisionPolicy):
    def decide(self, probe: ContactProbeResult, threshold: float) -> ExtractionDecision:
        observations = [
            {
                "other_block": contact.other_block,
                "observed_ratio": contact.observed_ratio,
            }
            for contact in probe.contacts
        ]
        posterior = PairwiseFrictionPosterior(self.grid, self.prior, self.sigma)
        summary = posterior.infer(observations, "max")
        if probe.structural_collapse or probe.non_target_safety_violation:
            return ExtractionDecision(False, "probe_failure", summary.mean, summary.ci_high)
        return ExtractionDecision(
            summary.ci_high <= threshold,
            "posterior_upper_bound",
            summary.mean,
            summary.ci_high,
        )


class OracleSameBlockPolicy(SameBlockDecisionPolicy):
    def __init__(self, true_friction: float):
        super().__init__()
        self.true_friction = float(true_friction)

    def decide(self, probe: ContactProbeResult, threshold: float) -> ExtractionDecision:
        if probe.structural_collapse or probe.non_target_safety_violation:
            return ExtractionDecision(False, "probe_failure", self.true_friction, self.true_friction)
        return ExtractionDecision(
            self.true_friction <= threshold,
            "oracle_friction",
            self.true_friction,
            self.true_friction,
        )
