"""Deterministic JengaBench scenarios, episode execution, and raw-result export."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

import numpy as np
import yaml

from .policies import POLICY_REGISTRY, ExtractionCommand, Policy


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    seed: int
    split: str
    difficulty: str
    perturbation: float
    friction: float
    mass_jitter: float
    friction_std: float = 0.0
    timestep: float = 0.002
    solver_iterations: int = 100


@dataclass
class EpisodeResult:
    scenario_id: str
    seed: int
    split: str
    difficulty: str
    algorithm: str
    success: bool
    collapse: bool
    target_extracted: bool
    target_block_id: int
    target_clearance: float
    final_target_clearance: float
    non_target_max_displacement: float
    tower_height_loss: float
    max_tilt_deg: float
    extraction_time: float
    sim_time: float
    wall_time: float
    failure_reason: str
    metadata: dict[str, Any]

    def to_row(self) -> dict[str, Any]:
        row = asdict(self)
        row["metadata"] = json.dumps(self.metadata, sort_keys=True)
        return row


def generate_scenarios(
    split: str,
    count: int,
    start_seed: int,
    difficulties: Iterable[str] = ("nominal", "uncertain", "perturbed"),
) -> list[Scenario]:
    if split not in {"train", "dev", "test"}:
        raise ValueError(f"Unknown split: {split}")
    if count < 0:
        raise ValueError("count must be non-negative")
    profiles = {
        "nominal": (0.0, 0.50, 0.00, 0.00),
        "uncertain": (0.001, 0.50, 0.10, 0.05),
        "perturbed": (0.003, 0.50, 0.15, 0.10),
    }
    difficulty_names = list(difficulties)
    if not difficulty_names:
        raise ValueError("At least one difficulty is required")
    scenarios: list[Scenario] = []
    for index in range(count):
        difficulty = difficulty_names[index % len(difficulty_names)]
        perturbation, friction, mass_jitter, friction_std = profiles[difficulty]
        seed = start_seed + index
        scenarios.append(
            Scenario(
                scenario_id=f"{split}-{difficulty}-{seed}",
                seed=seed,
                split=split,
                difficulty=difficulty,
                perturbation=perturbation,
                friction=friction,
                mass_jitter=mass_jitter,
                friction_std=friction_std,
            )
        )
    return scenarios


def load_scenarios(path: str | Path) -> list[Scenario]:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    return [Scenario(**item) for item in payload["scenarios"]]


def _blocks_config(env: Any) -> Any:
    config = env.config
    return getattr(config, "blocks", config)


def _physics_config(env: Any) -> Any:
    config = env.config
    return getattr(config, "physics", config)


def _block_length(env: Any) -> float:
    blocks = _blocks_config(env)
    dimensions = getattr(blocks, "dimensions_m", None)
    if dimensions is not None:
        return float(dimensions[0])
    return float(getattr(blocks, "block_length", 0.075))


def _block_mass(env: Any) -> float:
    blocks = _blocks_config(env)
    return float(getattr(blocks, "mass_kg", getattr(blocks, "block_mass", 0.02)))


def _timestep(env: Any) -> float:
    physics = _physics_config(env)
    return float(getattr(physics, "timestep_s", getattr(physics, "timestep", 0.002)))


def _state_position(state: dict[str, Any]) -> np.ndarray:
    return np.asarray(state["position"], dtype=float)


def _state_velocity(state: dict[str, Any]) -> np.ndarray:
    for key in ("linear_velocity", "velocity", "lin_vel"):
        if key in state:
            return np.asarray(state[key], dtype=float)
    return np.zeros(3)


def _state_quaternion(state: dict[str, Any]) -> np.ndarray:
    return np.asarray(state.get("quaternion", [1.0, 0.0, 0.0, 0.0]), dtype=float)


def _axis_from_state(state: dict[str, Any]) -> np.ndarray:
    from scipy.spatial.transform import Rotation

    quat = _state_quaternion(state)
    if abs(np.linalg.norm(quat) - 1.0) > 1e-6:
        quat = quat / np.linalg.norm(quat)
    return Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 0]


def _tilt_deg(state: dict[str, Any]) -> float:
    from scipy.spatial.transform import Rotation

    quat = _state_quaternion(state)
    if abs(np.linalg.norm(quat) - 1.0) > 1e-6:
        quat = quat / np.linalg.norm(quat)
    up = Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 2]
    return float(np.degrees(np.arccos(np.clip(up[2], -1.0, 1.0))))


def _measure(env: Any, initial: dict[int, np.ndarray], target_id: int) -> dict[str, float]:
    displacements = []
    tilts = []
    heights = []
    for block_id in env.block_ids:
        if int(block_id) == target_id:
            continue
        state = env.get_block_state(int(block_id))
        pos = _state_position(state)
        heights.append(pos[2])
        tilts.append(_tilt_deg(state))
        displacements.append(float(np.linalg.norm(pos - initial[int(block_id)])))
    return {
        "non_target_max_displacement": max(displacements, default=0.0),
        "non_target_max_z": max(heights, default=0.0),
        "max_tilt_deg": max(tilts, default=0.0),
    }


def run_episode(
    env: Any,
    scenario: Scenario,
    policy: Policy,
    rng_seed: int | None = None,
    max_seconds: float = 8.0,
    settle_seconds: float = 1.0,
    post_settle_seconds: float = 0.5,
    clearance_factor: float = 1.1,
    collapse_displacement: float = 0.025,
    collapse_height_loss: float = 0.02,
    collapse_tilt_deg: float = 45.0,
) -> EpisodeResult:
    """Run one physically simulated extraction episode and return raw metrics."""

    wall_start = time.perf_counter()
    env.reset(seed=scenario.seed)
    env.settle(seconds=settle_seconds)
    initial = {int(i): _state_position(env.get_block_state(int(i))) for i in env.block_ids}
    rng = np.random.default_rng(scenario.seed if rng_seed is None else rng_seed)
    command: ExtractionCommand = policy.choose(env, rng)
    target_id = int(command.block_id)
    initial_target = initial[target_id].copy()
    target_state = env.get_block_state(target_id)
    axis = _axis_from_state(target_state)
    axis[2] = 0.0
    norm = float(np.linalg.norm(axis))
    if norm < 1e-8:
        axis = np.array([1.0, 0.0, 0.0])
    else:
        axis /= norm
    directed_axis = axis * float(np.sign(command.direction))
    block_length = _block_length(env)
    clearance = clearance_factor * block_length
    block_mass = float(target_state.get("mass", _block_mass(env)))
    initial_measure = _measure(env, initial, target_id)
    initial_height = initial_measure["non_target_max_z"]

    sim_time = 0.0
    timestep = _timestep(env)
    extracted = False
    aborted = False
    collapse = False
    failure_reason = "timeout"
    extraction_time = 0.0
    max_target_clearance = 0.0
    measure = initial_measure
    kp = 120.0

    while sim_time < max_seconds:
        state = env.get_block_state(target_id)
        velocity = _state_velocity(state)
        signed_speed = float(np.dot(velocity, directed_axis))
        force_mag = float(np.clip(kp * (command.target_speed - signed_speed), -command.max_force, command.max_force))
        force = directed_axis * force_mag
        force[2] += command.lift_fraction * block_mass * 9.81
        env.clear_wrenches()
        env.apply_extraction_wrench(target_id, force, torque_xyz=np.zeros(3))
        env.step(1)
        sim_time += timestep
        measure = _measure(env, initial, target_id)
        height_loss = max(0.0, initial_height - measure["non_target_max_z"])
        measure["tower_height_loss"] = height_loss
        if not env.is_finite():
            collapse = True
            failure_reason = "non_finite"
            break
        if (
            measure["non_target_max_displacement"] > collapse_displacement
            or height_loss > collapse_height_loss
            or measure["max_tilt_deg"] > collapse_tilt_deg
        ):
            collapse = True
            failure_reason = "collapse"
            break
        if (
            command.safety_abort_displacement is not None
            and measure["non_target_max_displacement"] > command.safety_abort_displacement
        ):
            aborted = True
            failure_reason = "safety_abort"
            break
        current_target = _state_position(env.get_block_state(target_id))
        current_clearance = float(np.dot(current_target - initial_target, directed_axis))
        max_target_clearance = max(max_target_clearance, current_clearance)
        if current_clearance >= clearance:
            extracted = True
            extraction_time = sim_time
            failure_reason = ""
            break

    env.clear_wrenches()
    if (extracted or aborted) and not collapse:
        env.settle(seconds=post_settle_seconds)
        sim_time += post_settle_seconds
        measure = _measure(env, initial, target_id)
        height_loss = max(0.0, initial_height - measure["non_target_max_z"])
        measure["tower_height_loss"] = height_loss
        if not env.is_finite():
            collapse = True
            failure_reason = "non_finite"
        elif (
            measure["non_target_max_displacement"] > collapse_displacement
            or height_loss > collapse_height_loss
            or measure["max_tilt_deg"] > collapse_tilt_deg
        ):
            collapse = True
            failure_reason = "post_extraction_collapse" if extracted else "post_abort_collapse"

    final_target = _state_position(env.get_block_state(target_id))
    final_target_clearance = float(np.dot(final_target - initial_target, directed_axis))
    max_target_clearance = max(max_target_clearance, final_target_clearance)
    success = bool(extracted and not collapse and env.is_finite())
    return EpisodeResult(
        scenario_id=scenario.scenario_id,
        seed=scenario.seed,
        split=scenario.split,
        difficulty=scenario.difficulty,
        algorithm=policy.name,
        success=success,
        collapse=collapse,
        target_extracted=extracted,
        target_block_id=target_id,
        target_clearance=max_target_clearance,
        final_target_clearance=final_target_clearance,
        non_target_max_displacement=measure["non_target_max_displacement"],
        tower_height_loss=measure["tower_height_loss"],
        max_tilt_deg=measure["max_tilt_deg"],
        extraction_time=extraction_time,
        sim_time=sim_time,
        wall_time=time.perf_counter() - wall_start,
        failure_reason=failure_reason if not success else "",
        metadata={
            "command": asdict(command),
            "friction": scenario.friction,
            "friction_std": scenario.friction_std,
            "mass_jitter": scenario.mass_jitter,
            "perturbation": scenario.perturbation,
            "clearance_threshold": clearance,
            "collapse_tilt_threshold_deg": collapse_tilt_deg,
        },
    )


class BenchmarkRunner:
    """Batch runner that appends one raw JSONL row per episode."""

    def __init__(self, env_factory: Callable[[Scenario], Any], output_path: str | Path):
        self.env_factory = env_factory
        self.output_path = Path(output_path)

    def run(
        self,
        scenarios: Iterable[Scenario],
        algorithms: Iterable[str],
        max_seconds: float = 8.0,
        settle_seconds: float = 1.0,
        limit: int | None = None,
    ) -> list[EpisodeResult]:
        unknown = set(algorithms) - set(POLICY_REGISTRY)
        if unknown:
            raise ValueError(f"Unknown algorithms: {sorted(unknown)}")
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        results: list[EpisodeResult] = []
        with self.output_path.open("a", encoding="utf-8") as handle:
            for scenario in list(scenarios)[:limit]:
                for algorithm in algorithms:
                    env = self.env_factory(scenario)
                    policy = POLICY_REGISTRY[algorithm]()
                    result = run_episode(
                        env,
                        scenario,
                        policy,
                        max_seconds=max_seconds,
                        settle_seconds=settle_seconds,
                    )
                    handle.write(json.dumps(result.to_row(), sort_keys=True) + "\n")
                    handle.flush()
                    results.append(result)
        return results
