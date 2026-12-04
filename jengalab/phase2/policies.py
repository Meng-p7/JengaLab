"""Leak-free Phase-2 policies for active contact identification."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.spatial.transform import Rotation

from .actions import AbortAction, Action, ExtractAction, ProbeAction, RetreatAction
from .observations import Observation, ProbeResult


def _tilt_deg(block: Any) -> float:
    quat = np.asarray(block.quaternion, dtype=float)
    up = Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 2]
    return float(np.degrees(np.arccos(np.clip(up[2], -1.0, 1.0))))


def _axis(block: Any) -> np.ndarray:
    quat = np.asarray(block.quaternion, dtype=float)
    axis = Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 0]
    axis[2] = 0.0
    return axis / max(float(np.linalg.norm(axis)), 1e-12)


def _same_layer_neighbors(block: Any, observation: Observation) -> int:
    return sum(
        other.block_id != block.block_id
        and other.layer == block.layer
        and float(np.linalg.norm(other.position[:2] - block.position[:2])) < 0.03
        for other in observation.blocks
    )


def _above_count(block: Any, observation: Observation) -> int:
    return sum(
        other.layer > block.layer
        and abs(other.position[0] - block.position[0]) < 0.04
        and abs(other.position[1] - block.position[1]) < 0.04
        for other in observation.blocks
    )


def _contact_degree(block_id: int, observation: Observation) -> int:
    return sum(
        block_id in (contact.block_a, contact.block_b)
        for contact in observation.contacts
    )


def _nominal_mass(observation: Observation) -> float:
    return float(observation.public_prior.get("nominal_mass_kg", 0.020))


def _friction_bounds(observation: Observation) -> tuple[float, float]:
    bounds = observation.public_prior.get("friction_range", [0.1, 0.9])
    return float(bounds[0]), float(bounds[1])


def _edge_candidates(observation: Observation) -> list[Any]:
    candidates = [
        block
        for block in observation.blocks
        if block.block_id not in observation.extracted
        and _same_layer_neighbors(block, observation) <= 1
        and _tilt_deg(block) < 5.0
    ]
    if not candidates:
        candidates = [block for block in observation.blocks if block.block_id not in observation.extracted]
    return sorted(candidates, key=lambda block: (-block.layer, block.block_id))


def _static_block_score(block: Any, observation: Observation) -> float:
    return (
        0.25 * _same_layer_neighbors(block, observation)
        + 0.03 * _above_count(block, observation)
        + 0.01 * block.layer
        + 0.02 * _tilt_deg(block)
    )


def _choose_static_block(observation: Observation) -> Any:
    return min(_edge_candidates(observation), key=lambda block: (_static_block_score(block, observation), block.block_id))


def _choose_direction(block: Any, observation: Observation, rng: np.random.Generator) -> int:
    del rng
    axis = _axis(block)
    clearances = []
    for direction in (-1, 1):
        directed = axis * direction
        distances = []
        for other in observation.blocks:
            if other.block_id == block.block_id:
                continue
            relative = other.position - block.position
            along = float(np.dot(relative, directed))
            lateral = float(np.linalg.norm(relative - along * directed))
            if along > 0 and lateral < 0.0375:
                distances.append(along - 0.075)
        clearances.append(min(distances, default=0.15))
    if abs(clearances[0] - clearances[1]) < 1e-6:
        return 1 if block.block_id % 2 == 0 else -1
    return -1 if clearances[0] > clearances[1] else 1


class Phase2Policy(ABC):
    name = "base"

    def reset(self, observation: Observation) -> None:
        del observation

    @abstractmethod
    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        raise NotImplementedError

    def report(self) -> dict[str, Any]:
        return {}


class NoProbeStaticPolicy(Phase2Policy):
    name = "no_probe_static"

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        block = _choose_static_block(observation)
        return ExtractAction(
            block.block_id,
            _choose_direction(block, observation, rng),
            target_speed=0.02,
            lift_fraction=0.35,
            max_force=3.0,
        )


class FrictionPosterior:
    """Hierarchical friction posterior from force ratio and time-to-limit probes."""

    def __init__(self, observation: Observation, grid_size: int = 81):
        low, high = _friction_bounds(observation)
        self.grid = np.linspace(low, high, grid_size)
        prior = np.exp(-0.5 * ((self.grid - 0.5) / 0.18) ** 2)
        self.prior = prior / prior.sum()
        self.global_weights = self.prior.copy()
        self.weights = {block.block_id: self.prior.copy() for block in observation.blocks}
        self.probed: set[int] = set()

    @staticmethod
    def _expected_time_to_limit(friction: np.ndarray | float) -> np.ndarray:
        return 0.17 + 0.26 * np.asarray(friction)

    def _likelihood(self, result: ProbeResult) -> np.ndarray:
        ratio = float(result.max_friction_ratio)
        ratio_likelihood = np.exp(-0.5 * ((ratio - self.grid) / 0.05) ** 2)
        if result.aborted and result.max_target_displacement >= 0.009:
            expected_time = self._expected_time_to_limit(self.grid)
            time_likelihood = np.exp(-0.5 * ((result.duration - expected_time) / 0.02) ** 2)
        else:
            expected_displacement = 0.38 * np.exp(-3.2 * (self.grid - 0.2))
            time_likelihood = np.exp(
                -0.5 * ((result.max_target_displacement - expected_displacement) / 0.06) ** 2
            )
        return ratio_likelihood * time_likelihood

    def update(self, block_id: int, result: ProbeResult) -> None:
        likelihood = self._likelihood(result)
        local = self.weights[block_id] * likelihood
        local /= max(float(local.sum()), 1e-15)
        global_posterior = self.global_weights * likelihood
        global_posterior /= max(float(global_posterior.sum()), 1e-15)
        self.weights[block_id] = local
        self.global_weights = global_posterior
        self.probed.add(block_id)

    def _distribution(self, block_id: int) -> np.ndarray:
        return self.weights[block_id] if block_id in self.probed else self.global_weights

    def mean(self, block_id: int) -> float:
        return float(np.dot(self._distribution(block_id), self.grid))

    def std(self, block_id: int) -> float:
        weights = self._distribution(block_id)
        mean = float(np.dot(weights, self.grid))
        return float(np.sqrt(np.dot(weights, (self.grid - mean) ** 2)))

    def entropy(self, block_id: int) -> float:
        weights = self.global_weights
        return float(-np.sum(weights * np.log(np.maximum(weights, 1e-15))))

    def expected_information_gain(self, block_id: int) -> float:
        del block_id
        current = self.entropy(0)
        expected_entropy = 0.0
        for friction, weight in zip(self.grid, self.global_weights):
            if weight < 1e-6:
                continue
            synthetic = ProbeResult(
                block_id=0,
                direction=1,
                peak_force=0.22,
                duration=float(self._expected_time_to_limit(friction)),
                slip_force=0.08,
                max_target_displacement=0.010,
                max_friction_ratio=float(friction),
                aborted=True,
                collapse=False,
            )
            trial = self.global_weights * self._likelihood(synthetic)
            trial /= max(float(trial.sum()), 1e-15)
            expected_entropy += float(weight) * float(-np.sum(trial * np.log(np.maximum(trial, 1e-15))))
        return max(0.0, current - expected_entropy)

    def report(self) -> dict[str, float]:
        mean = float(np.dot(self.global_weights, self.grid))
        std = float(np.sqrt(np.dot(self.global_weights, (self.grid - mean) ** 2)))
        return {"mean": mean, "std": std, "entropy": self.entropy(0), "probed_blocks": len(self.probed)}


def _probe_candidates(observation: Observation) -> list[Any]:
    candidates = [block for block in _edge_candidates(observation) if block.layer >= 16]
    return candidates or _edge_candidates(observation)


class RandomProbeStaticPolicy(NoProbeStaticPolicy):
    name = "random_probe_static"

    def __init__(self, max_probes: int = 1):
        self.max_probes = max_probes
        self.probes = 0

    def reset(self, observation: Observation) -> None:
        self.probes = 0

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        if self.probes < self.max_probes:
            block = _probe_candidates(observation)[int(rng.integers(len(_probe_candidates(observation))))]
            self.probes += 1
            return ProbeAction(block.block_id, _choose_direction(block, observation, rng), 0.22, 0.45)
        return super().act(observation, rng)


class GridProbeStaticPolicy(NoProbeStaticPolicy):
    name = "grid_probe_static"

    def __init__(self):
        self.probes = 0
        self.block_id: int | None = None

    def reset(self, observation: Observation) -> None:
        self.probes = 0
        self.block_id = None

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        if self.probes < 2:
            if self.block_id is None:
                self.block_id = _probe_candidates(observation)[0].block_id
            block = observation.block(self.block_id)
            peak_force = (0.10, 0.20)[self.probes]
            self.probes += 1
            return ProbeAction(block.block_id, _choose_direction(block, observation, rng), peak_force, 0.40)
        return super().act(observation, rng)


class ActiveProbeStaticPolicy(NoProbeStaticPolicy):
    """Risk-normalized expected information gain with posterior-based control."""

    name = "active_probe_static"

    def __init__(self, max_probes: int = 2, use_risk_normalization: bool = True,
                 use_posterior_control: bool = False):
        self.max_probes = max_probes
        self.use_risk_normalization = use_risk_normalization
        self.use_posterior_control = use_posterior_control
        self.probes = 0
        self.posterior: FrictionPosterior | None = None
        self.last_probe: ProbeResult | None = None

    def reset(self, observation: Observation) -> None:
        self.probes = 0
        self.posterior = FrictionPosterior(observation)
        self.last_probe = None

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        if observation.last_probe is not None and observation.last_probe is not self.last_probe:
            self.last_probe = observation.last_probe
            assert self.posterior is not None
            self.posterior.update(self.last_probe.block_id, self.last_probe)
        assert self.posterior is not None
        if self.probes < self.max_probes:
            best: tuple[float, int, int] | None = None
            for block in _probe_candidates(observation):
                information = self.posterior.expected_information_gain(block.block_id)
                risk = 0.22 / (_nominal_mass(observation) * 9.81) * (1.0 + 0.15 * _above_count(block, observation))
                risk += 0.01 * _tilt_deg(block)
                score = information / (risk + 0.05) if self.use_risk_normalization else information
                candidate = (score, block.block_id, _choose_direction(block, observation, rng))
                if best is None or candidate > best:
                    best = candidate
            if best is not None:
                self.probes += 1
                return ProbeAction(best[1], best[2], 0.22, 0.45)
        candidates = _edge_candidates(observation)
        unprobed = [item for item in candidates if item.block_id not in self.posterior.probed]
        block = min(
            unprobed or candidates,
            key=lambda item: (
                _static_block_score(item, observation) + 0.5 * self.posterior.std(item.block_id),
                item.block_id,
            ),
        )
        if self.use_posterior_control:
            friction = self.posterior.mean(block.block_id)
            lift = float(np.clip(0.15 + 0.5 * (friction - 0.3), 0.15, 0.45))
            force = float(np.clip(1.5 + 4.0 * friction, 2.5, 5.0))
        else:
            lift, force = 0.35, 3.0
        return ExtractAction(
            block.block_id,
            _choose_direction(block, observation, rng),
            target_speed=0.02,
            lift_fraction=lift,
            max_force=force,
        )

    def report(self) -> dict[str, Any]:
        return {} if self.posterior is None else self.posterior.report()


class ActiveProbeNoRiskPolicy(ActiveProbeStaticPolicy):
    name = "active_probe_no_risk"

    def __init__(self):
        super().__init__(use_risk_normalization=False)


class ActiveProbeControlPolicy(ActiveProbeStaticPolicy):
    name = "active_probe_control"

    def __init__(self):
        super().__init__(use_posterior_control=True)


class OracleFrictionPolicy(NoProbeStaticPolicy):
    """Evaluator-only diagnostic upper bound; never eligible for main ranking."""

    name = "oracle_friction"

    def __init__(self):
        self.friction: dict[int, float] = {}

    def set_oracle(self, friction: dict[int, float]) -> None:
        self.friction = dict(friction)

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        if not self.friction:
            raise RuntimeError("Oracle friction was not injected by the evaluator")
        block = _choose_static_block(observation)
        mu = float(self.friction[block.block_id])
        lift = float(np.clip(0.35 + 0.20 * (mu - 0.5), 0.25, 0.50))
        force = float(np.clip(2.5 + 2.0 * mu, 3.0, 5.0))
        return ExtractAction(
            block.block_id,
            _choose_direction(block, observation, rng),
            target_speed=0.02,
            lift_fraction=lift,
            max_force=force,
        )


class ActiveProbeRiskAwarePolicy(ActiveProbeStaticPolicy):
    """Use the identified friction posterior to abstain before unsafe extraction."""

    name = "active_probe_risk_aware"

    def __init__(self, risk_threshold: float = 0.62):
        super().__init__()
        if not 0.0 < risk_threshold < 1.0:
            raise ValueError("risk_threshold must be between 0 and 1")
        self.risk_threshold = float(risk_threshold)

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        if self.probes >= self.max_probes:
            assert self.posterior is not None
            candidates = _edge_candidates(observation)
            reference = candidates[0].block_id if candidates else 0
            if self.posterior.mean(reference) > self.risk_threshold:
                return AbortAction()
        return super().act(observation, rng)


class OracleRiskAwarePolicy(NoProbeStaticPolicy):
    """Evaluator-only diagnostic: perfect friction information with abstention."""

    name = "oracle_risk_aware"

    def __init__(self, risk_threshold: float = 0.62):
        if not 0.0 < risk_threshold < 1.0:
            raise ValueError("risk_threshold must be between 0 and 1")
        self.risk_threshold = float(risk_threshold)
        self.friction: dict[int, float] = {}

    def set_oracle(self, friction: dict[int, float]) -> None:
        self.friction = dict(friction)

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        if not self.friction:
            raise RuntimeError("Oracle friction was not injected by the evaluator")
        block = _choose_static_block(observation)
        if float(self.friction[block.block_id]) > self.risk_threshold:
            return AbortAction()
        return ExtractAction(
            block.block_id,
            _choose_direction(block, observation, rng),
            target_speed=0.02,
            lift_fraction=0.35,
            max_force=3.0,
        )


class ContactGraphStaticPolicy(Phase2Policy):
    """GBDM-inspired structural baseline using only observed contact degree."""

    name = "contact_graph_static"

    def act(self, observation: Observation, rng: np.random.Generator) -> Action:
        def score(block: Any) -> tuple[float, int]:
            return (
                _static_block_score(block, observation) + 0.05 * _contact_degree(block.block_id, observation),
                block.block_id,
            )

        block = min(_edge_candidates(observation), key=score)
        return ExtractAction(
            block.block_id,
            _choose_direction(block, observation, rng),
            target_speed=0.02,
            lift_fraction=0.35,
            max_force=3.0,
        )


PHASE2_POLICIES: dict[str, type[Phase2Policy]] = {
    NoProbeStaticPolicy.name: NoProbeStaticPolicy,
    ContactGraphStaticPolicy.name: ContactGraphStaticPolicy,
    RandomProbeStaticPolicy.name: RandomProbeStaticPolicy,
    GridProbeStaticPolicy.name: GridProbeStaticPolicy,
    ActiveProbeStaticPolicy.name: ActiveProbeStaticPolicy,
    ActiveProbeControlPolicy.name: ActiveProbeControlPolicy,
    ActiveProbeNoRiskPolicy.name: ActiveProbeNoRiskPolicy,
    ActiveProbeRiskAwarePolicy.name: ActiveProbeRiskAwarePolicy,
    OracleFrictionPolicy.name: OracleFrictionPolicy,
    OracleRiskAwarePolicy.name: OracleRiskAwarePolicy,
}
