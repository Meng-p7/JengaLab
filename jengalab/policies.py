"""Extraction policies for the JengaBench single-block task."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.spatial.transform import Rotation


@dataclass(frozen=True)
class ExtractionCommand:
    """Physical wrench controller set-point for one extraction episode."""

    block_id: int
    direction: int = 1
    target_speed: float = 0.03
    lift_fraction: float = 0.2
    max_force: float = 5.0
    safety_abort_displacement: float | None = None


class Policy(ABC):
    name = "base"

    @abstractmethod
    def choose(self, env: Any, rng: np.random.Generator) -> ExtractionCommand:
        raise NotImplementedError


def _config(env: Any) -> Any:
    return getattr(env, "config", getattr(env, "physics_config", None))


def _default_mass(env: Any) -> float:
    cfg = _config(env)
    blocks = getattr(cfg, "blocks", cfg)
    return float(getattr(blocks, "mass_kg", getattr(blocks, "block_mass", 0.02)))


def _block_width(env: Any) -> float:
    cfg = _config(env)
    blocks = getattr(cfg, "blocks", cfg)
    dimensions = getattr(blocks, "dimensions_m", None)
    if dimensions is not None:
        return float(dimensions[1])
    return float(getattr(blocks, "block_width", 0.025))


def _block_length(env: Any) -> float:
    cfg = _config(env)
    blocks = getattr(cfg, "blocks", cfg)
    dimensions = getattr(blocks, "dimensions_m", None)
    if dimensions is not None:
        return float(dimensions[0])
    return float(getattr(blocks, "block_length", 0.075))


def _tilt_deg(state: dict[str, Any]) -> float:
    quat = np.asarray(state.get("quaternion", [1.0, 0.0, 0.0, 0.0]), dtype=float)
    if abs(np.linalg.norm(quat) - 1.0) > 1e-6:
        quat = quat / np.linalg.norm(quat)
    up = Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 2]
    return float(np.degrees(np.arccos(np.clip(up[2], -1.0, 1.0))))


def _states(env: Any) -> list[dict[str, Any]]:
    return [env.get_block_state(int(block_id)) for block_id in env.block_ids]


def _position(state: dict[str, Any]) -> np.ndarray:
    return np.asarray(state["position"], dtype=float)


def _mass(state: dict[str, Any], default: float) -> float:
    return float(state.get("mass", default))


def _local_x(state: dict[str, Any]) -> np.ndarray:
    quat = np.asarray(state.get("quaternion", [1.0, 0.0, 0.0, 0.0]), dtype=float)
    if quat.shape == (4,) and abs(np.linalg.norm(quat) - 1.0) > 1e-6:
        quat = quat / np.linalg.norm(quat)
    return Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 0]


def _com(states: list[dict[str, Any]], default_mass: float, exclude: int | None = None,
         mass_override: dict[int, float] | None = None) -> np.ndarray:
    total = 0.0
    weighted = np.zeros(3)
    for state in states:
        block_id = int(state["block_id"])
        if block_id == exclude:
            continue
        mass = (mass_override or {}).get(block_id, _mass(state, default_mass))
        total += mass
        weighted += mass * _position(state)
    return weighted / max(total, 1e-12)


def _base_center(states: list[dict[str, Any]]) -> np.ndarray:
    bottom = [s for s in states if int(s.get("layer", -1)) == 0]
    return np.mean([_position(s) for s in bottom], axis=0)


def _above_count(state: dict[str, Any], states: list[dict[str, Any]]) -> int:
    layer = int(state.get("layer", 0))
    z = _position(state)[2]
    return sum(
        int(other.get("layer", -1)) > layer
        and abs(_position(other)[0] - _position(state)[0]) < 0.04
        and abs(_position(other)[1] - _position(state)[1]) < 0.04
        for other in states
    ) + sum(
        int(other.get("layer", -1)) == layer and _position(other)[2] > z + 1e-6
        for other in states
    )


def _same_layer_neighbors(state: dict[str, Any], states: list[dict[str, Any]]) -> int:
    layer = int(state.get("layer", 0))
    center = _position(state)
    return sum(
        int(other.get("layer", -1)) == layer
        and int(other["block_id"]) != int(state["block_id"])
        and float(np.linalg.norm(_position(other)[:2] - center[:2])) < 0.03
        for other in states
    )


def _end_clearance(state: dict[str, Any], states: list[dict[str, Any]], direction: int,
                   block_length: float, block_width: float) -> float:
    axis = _local_x(state)
    axis[2] = 0.0
    norm = float(np.linalg.norm(axis))
    if norm < 1e-8:
        return block_length
    axis *= direction / norm
    center = _position(state)
    clearances = []
    for other in states:
        if int(other["block_id"]) == int(state["block_id"]):
            continue
        relative = _position(other) - center
        along = float(np.dot(relative, axis))
        lateral = float(np.linalg.norm(relative - along * axis))
        if along > 0.0 and lateral < 1.5 * block_width:
            clearances.append(along - block_length)
    return min(clearances, default=2.0 * block_length)


class RandomPolicy(Policy):
    name = "random"

    def choose(self, env: Any, rng: np.random.Generator) -> ExtractionCommand:
        block_id = int(rng.choice(env.block_ids))
        return ExtractionCommand(
            block_id=block_id,
            direction=int(rng.choice([-1, 1])),
            target_speed=float(rng.uniform(0.01, 0.06)),
            lift_fraction=float(rng.uniform(0.0, 0.5)),
            max_force=float(rng.uniform(1.0, 8.0)),
        )


class StaticComPolicy(Policy):
    """Minimize a static COM-margin proxy with a mild accessibility penalty."""

    name = "static_com"

    def __init__(
        self,
        target_speed: float = 0.02,
        lift_fraction: float = 0.35,
        max_force: float = 3.0,
        safety_abort_displacement: float | None = None,
    ):
        if target_speed <= 0 or max_force <= 0:
            raise ValueError("static-COM speed and force limits must be positive")
        self.target_speed = float(target_speed)
        self.lift_fraction = float(lift_fraction)
        self.max_force = float(max_force)
        self.safety_abort_displacement = safety_abort_displacement

    def choose(self, env: Any, rng: np.random.Generator) -> ExtractionCommand:
        states = _states(env)
        default_mass = _default_mass(env)
        base = _base_center(states)
        half_base = 1.5 * _block_width(env)
        best: tuple[float, int] | None = None
        for state in states:
            block_id = int(state["block_id"])
            com = _com(states, default_mass, exclude=block_id)
            margin = max(abs(com[0] - base[0]), abs(com[1] - base[1])) / half_base
            neighbors = _same_layer_neighbors(state, states)
            score = (
                margin
                + 0.20 * neighbors
                + 0.03 * _above_count(state, states)
                + 0.01 * int(state.get("layer", 0))
            )
            if best is None or score < best[0]:
                best = (score, block_id)
        assert best is not None
        direction = int(rng.choice([-1, 1]))
        return ExtractionCommand(
            best[1],
            direction=direction,
            target_speed=self.target_speed,
            lift_fraction=self.lift_fraction,
            max_force=self.max_force,
            safety_abort_displacement=self.safety_abort_displacement,
        )


class RobustComPolicy(Policy):
    """Uncertainty-aware COM margin plus conservative friction/force set-points."""

    name = "robust_com"

    def choose(self, env: Any, rng: np.random.Generator) -> ExtractionCommand:
        states = _states(env)
        default_mass = _default_mass(env)
        base = _base_center(states)
        half_base = 1.5 * _block_width(env)
        best: tuple[float, int] | None = None
        for state in states:
            block_id = int(state["block_id"])
            margins = []
            for _ in range(16):
                mass_override = {
                    int(s["block_id"]): default_mass * float(rng.uniform(0.85, 1.15))
                    for s in states
                }
                com = _com(states, default_mass, exclude=block_id, mass_override=mass_override)
                margins.append(max(abs(com[0] - base[0]), abs(com[1] - base[1])) / half_base)
            above = _above_count(state, states)
            neighbors = _same_layer_neighbors(state, states)
            mu = float(rng.uniform(0.35, 0.65))
            load = default_mass * 9.81 * (1.0 + 0.35 * above)
            force_proxy = mu * load / 5.0
            score = (
                float(np.mean(margins) + np.std(margins))
                + 0.20 * neighbors
                + 0.02 * above
                + 0.1 * force_proxy
            )
            if best is None or score < best[0]:
                best = (score, block_id)
        assert best is not None
        direction = int(rng.choice([-1, 1]))
        return ExtractionCommand(best[1], direction=direction, target_speed=0.02, lift_fraction=0.35, max_force=3.0)


class GatedStaticComPolicy(StaticComPolicy):
    """Static COM selection with the dev-calibrated 15 mm safety gate."""

    name = "static_com_gated"

    def __init__(self):
        super().__init__(
            target_speed=0.02,
            lift_fraction=0.35,
            max_force=3.0,
            safety_abort_displacement=0.015,
        )


class SupportAwarePolicy(Policy):
    """Local support/pose risk with an early non-target-motion safety gate."""

    name = "support_aware"

    def __init__(
        self,
        abort_displacement: float = 0.005,
        target_speed: float = 0.01,
        lift_fraction: float = 0.20,
        max_force: float = 2.0,
    ):
        if abort_displacement <= 0 or target_speed <= 0 or max_force <= 0:
            raise ValueError("support-aware limits must be positive")
        self.abort_displacement = float(abort_displacement)
        self.target_speed = float(target_speed)
        self.lift_fraction = float(lift_fraction)
        self.max_force = float(max_force)

    def choose(self, env: Any, rng: np.random.Generator) -> ExtractionCommand:
        states = _states(env)
        default_mass = _default_mass(env)
        base = _base_center(states)
        half_base = 1.5 * _block_width(env)
        block_length = _block_length(env)
        block_width = _block_width(env)
        best: tuple[float, int, int] | None = None
        for state in states:
            block_id = int(state["block_id"])
            com = _com(states, default_mass, exclude=block_id)
            margin = max(abs(com[0] - base[0]), abs(com[1] - base[1])) / half_base
            neighbors = _same_layer_neighbors(state, states)
            above = _above_count(state, states)
            local_tilt = max(
                [_tilt_deg(state)]
                + [
                    _tilt_deg(other)
                    for other in states
                    if int(other.get("layer", -1)) == int(state.get("layer", 0))
                    and float(np.linalg.norm(_position(other)[:2] - _position(state)[:2])) < 0.03
                ]
            )
            clearances = {
                direction: _end_clearance(state, states, direction, block_length, block_width)
                for direction in (-1, 1)
            }
            direction = max(clearances, key=clearances.get)
            clearance_risk = max(0.0, 1.0 - clearances[direction] / block_length)
            score = (
                margin
                + 0.25 * neighbors
                + 0.03 * above
                + 0.01 * int(state.get("layer", 0))
                + 0.02 * local_tilt
                + 0.05 * clearance_risk
            )
            candidate = (score, block_id, direction)
            if best is None or candidate < best:
                best = candidate
        assert best is not None
        return ExtractionCommand(
            best[1],
            direction=best[2],
            target_speed=self.target_speed,
            lift_fraction=self.lift_fraction,
            max_force=self.max_force,
            safety_abort_displacement=self.abort_displacement,
        )


POLICY_REGISTRY: dict[str, type[Policy]] = {
    RandomPolicy.name: RandomPolicy,
    StaticComPolicy.name: StaticComPolicy,
    GatedStaticComPolicy.name: GatedStaticComPolicy,
    RobustComPolicy.name: RobustComPolicy,
    SupportAwarePolicy.name: SupportAwarePolicy,
}
