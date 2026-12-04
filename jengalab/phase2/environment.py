"""Leak-free Phase-2 environment built on the v1 rigid-body simulator."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
from typing import Any

import mujoco
import numpy as np
import yaml

from ..simulation import JengaConfig, JengaEnvironment
from .actions import ExtractAction, ProbeAction
from .observations import (
    BlockObservation,
    ContactObservation,
    Observation,
    ProbeResult as ObservationProbeResult,
)

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "configs" / "phase2_default.yaml"
_PUBLIC_KEYS = {"nominal_mass_kg", "friction_range", "timestep_s", "block_dimensions_m"}


def _finite_vector(value: Any, length: int, name: str) -> tuple[float, ...]:
    array = np.asarray(value, dtype=float)
    if array.shape != (length,) or not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must contain {length} finite numbers")
    return tuple(float(item) for item in array)


@dataclass(frozen=True)
class ProbeResult(ObservationProbeResult):
    """Probe outcome with safety and structural failure kept distinct."""

    safety_violation: bool = False
    structural_collapse: bool = False


def _load_raw_config(config: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    if config is None:
        raw = yaml.safe_load(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    elif isinstance(config, JengaConfig):
        raw = config.to_dict()
    elif isinstance(config, Mapping):
        raw = deepcopy(dict(config))
    else:
        raw = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ValueError("Phase-2 configuration root must be a mapping")
    raw = deepcopy(dict(raw))
    supplied_prior = raw.pop("public_prior", {})
    if not isinstance(supplied_prior, Mapping):
        raise ValueError("public_prior must be a mapping")
    unknown = set(supplied_prior) - _PUBLIC_KEYS
    if unknown:
        raise ValueError(f"unknown public_prior keys: {sorted(unknown)}")

    blocks = raw.get("blocks", {})
    physics = raw.get("physics", {})
    randomization = raw.get("randomization", {})
    prior = {
        "nominal_mass_kg": float(blocks.get("mass_kg", blocks.get("mass", 0.020))),
        "friction_range": [
            float(randomization.get("friction_min", 0.05)),
            float(randomization.get("friction_max", 1.5)),
        ],
        "timestep_s": float(physics.get("timestep_s", physics.get("timestep", 0.001))),
        "block_dimensions_m": list(
            blocks.get("dimensions_m", blocks.get("dimensions", (0.075, 0.025, 0.015)))
        ),
    }
    prior.update(deepcopy(dict(supplied_prior)))
    prior["friction_range"] = list(
        _finite_vector(prior["friction_range"], 2, "public_prior.friction_range")
    )
    prior["block_dimensions_m"] = list(
        _finite_vector(prior["block_dimensions_m"], 3, "public_prior.block_dimensions_m")
    )
    for key in ("nominal_mass_kg", "timestep_s"):
        prior[key] = float(prior[key])
        if not math.isfinite(prior[key]) or prior[key] <= 0:
            raise ValueError(f"public_prior.{key} must be finite and positive")
    friction_range = prior["friction_range"]
    if friction_range[0] < 0 or friction_range[0] > friction_range[1]:
        raise ValueError("public_prior.friction_range must be non-negative and ordered")
    if any(value <= 0 for value in prior["block_dimensions_m"]):
        raise ValueError("public_prior.block_dimensions_m must be positive")
    return raw, prior


class Phase2Environment:
    """Policy-facing facade that never returns the simulator's hidden state."""

    def __init__(self, config: Any = None):
        raw, public_prior = _load_raw_config(config)
        self._raw_config = deepcopy(raw)
        self._env = JengaEnvironment(raw)
        self._public_prior = deepcopy(public_prior)
        self._block_ids = tuple(int(item.block_id) for item in self._env.blocks)
        self._body_ids = np.asarray(self._env.body_ids, dtype=int)
        self._geom_to_block = {
            int(geom_id): -1
            for geom_id in range(self._env.model.ngeom)
            if int(self._env.model.geom_bodyid[geom_id]) == 0
        }
        self._geom_to_block.update(
            {int(item.geom_id): int(item.block_id) for item in self._env.blocks}
        )
        self._last_probe: ProbeResult | None = None
        self._extracted: list[int] = []
        self._done = False

    @property
    def block_ids(self) -> tuple[int, ...]:
        return self._block_ids

    @property
    def config(self) -> dict[str, Any]:
        """Return a copy containing public nominal values and ranges only."""

        return deepcopy(self._public_prior)

    @staticmethod
    def _substream_seed(seed: int, name: str) -> int:
        payload = f"JENGALAB_PHASE2/{seed}/{name}".encode("utf-8")
        return int.from_bytes(hashlib.sha256(payload).digest()[:8], "little")

    @staticmethod
    def _quaternion(axis: np.ndarray, angle: float) -> np.ndarray:
        axis = axis / max(float(np.linalg.norm(axis)), 1e-15)
        half = 0.5 * angle
        return np.concatenate(([math.cos(half)], axis * math.sin(half)))

    @staticmethod
    def _quaternion_multiply(left: np.ndarray, right: np.ndarray) -> np.ndarray:
        lw, lx, ly, lz = left
        rw, rx, ry, rz = right
        return np.array(
            [
                lw * rw - lx * rx - ly * ry - lz * rz,
                lw * rx + lx * rw + ly * rz - lz * ry,
                lw * ry - lx * rz + ly * rw + lz * rx,
                lw * rz + lx * ry - ly * rx + lz * rw,
            ],
            dtype=float,
        )

    def reset(self, seed: int) -> Observation:
        if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
            raise TypeError("seed must be an integer")
        seed = int(seed)
        self._env.reset(seed=seed, randomize=False, perturb=False)
        body_ids = np.asarray(self._env.body_ids, dtype=int)
        geom_ids = np.asarray(self._env.geom_ids, dtype=int)
        randomization = self._raw_config.get("randomization", {})
        initial = self._raw_config.get("initial_state", {})

        mass_rng = np.random.default_rng(self._substream_seed(seed, "mass"))
        mass_std = float(randomization.get("mass_relative_std", 0.0))
        if mass_std > 0:
            factors = np.maximum(1.0 + mass_rng.normal(0.0, mass_std, len(body_ids)), 1e-6)
            self._env.model.body_mass[body_ids] = self._env._base_body_mass * factors
            self._env.model.body_inertia[body_ids] = self._env._base_body_inertia * factors[:, None]

        friction_rng = np.random.default_rng(self._substream_seed(seed, "friction"))
        friction_std = float(randomization.get("friction_std", 0.0))
        if friction_std > 0:
            frictions = self._env.model.geom_friction[geom_ids, 0] + friction_rng.normal(
                0.0, friction_std, len(geom_ids)
            )
            self._env.model.geom_friction[geom_ids, 0] = np.clip(
                frictions,
                float(randomization.get("friction_min", 0.05)),
                float(randomization.get("friction_max", 1.5)),
            )

        perturbation_rng = np.random.default_rng(self._substream_seed(seed, "perturbation"))
        position_std = float(initial.get("position_perturbation_m", 0.0))
        rotation_std = float(initial.get("rotation_perturbation_rad", 0.0))
        if position_std > 0 or rotation_std > 0:
            for item in self._env.blocks:
                joint_id = mujoco.mj_name2id(
                    self._env.model,
                    mujoco.mjtObj.mjOBJ_JOINT,
                    f"j_b{item.block_id:03d}",
                )
                address = self._env.model.jnt_qposadr[joint_id]
                if position_std > 0:
                    noise = perturbation_rng.uniform(-position_std, position_std, 3)
                    noise[2] = perturbation_rng.uniform(0.0, position_std)
                    self._env.data.qpos[address : address + 3] += noise
                if rotation_std > 0:
                    axis = perturbation_rng.normal(size=3)
                    angle = perturbation_rng.uniform(-rotation_std, rotation_std)
                    rotation = self._quaternion(axis, angle)
                    self._env.data.qpos[address + 3 : address + 7] = self._quaternion_multiply(
                        self._env.data.qpos[address + 3 : address + 7], rotation
                    )

        mujoco.mj_setConst(self._env.model, self._env.data)
        self._env.data.qvel[:] = 0.0
        self._env.data.time = 0.0
        mujoco.mj_forward(self._env.model, self._env.data)
        self._env.settle(0.5)
        self._last_probe = None
        self._extracted.clear()
        self._done = False
        return self.observe()

    def observe(self) -> Observation:
        blocks = []
        for item in self._env.blocks:
            body_id = item.body_id
            dof = int(self._env.model.body_dofadr[body_id])
            blocks.append(
                BlockObservation(
                    block_id=int(item.block_id),
                    layer=int(item.layer),
                    slot=int(item.slot),
                    position=np.array(self._env.data.xpos[body_id], copy=True),
                    quaternion=np.array(self._env.data.xquat[body_id], copy=True),
                    linear_velocity=np.array(self._env.data.qvel[dof : dof + 3], copy=True),
                    angular_velocity=np.array(self._env.data.qvel[dof + 3 : dof + 6], copy=True),
                )
            )
        return Observation(
            time_s=float(self._env.data.time),
            blocks=tuple(blocks),
            contacts=self._observe_contacts(),
            last_probe=self._last_probe,
            extracted=tuple(self._extracted),
            done=bool(self._done),
            public_prior=deepcopy(self._public_prior),
        )

    def _observe_contacts(self) -> tuple[ContactObservation, ...]:
        contacts = []
        force = np.zeros(6, dtype=float)
        for index in range(int(self._env.data.ncon)):
            contact = self._env.data.contact[index]
            block_a = self._geom_to_block.get(int(contact.geom1))
            block_b = self._geom_to_block.get(int(contact.geom2))
            if block_a is None or block_b is None or (block_a == block_b == -1):
                continue
            mujoco.mj_contactForce(self._env.model, self._env.data, index, force)
            if not np.all(np.isfinite(force)):
                raise FloatingPointError("non-finite contact force")
            normal = max(0.0, float(force[0]))
            tangent = float(np.linalg.norm(force[1:3]))
            contacts.append(
                ContactObservation(
                    block_a=int(block_a),
                    block_b=int(block_b),
                    normal_force=normal,
                    tangent_force=tangent,
                    position=np.array(contact.pos, copy=True),
                )
            )
        return tuple(contacts)

    def settle(self, seconds: float) -> Observation:
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("seconds must be finite and non-negative")
        self._env.clear_wrenches()
        self._env.settle(seconds)
        return self.observe()

    def is_finite(self) -> bool:
        return bool(self._env.is_finite())

    def _positions(self) -> np.ndarray:
        return np.array(self._env.data.xpos[self._body_ids], copy=True)

    def _measure(
        self, initial_positions: np.ndarray, target_id: int, initial_height: float
    ) -> dict[str, float]:
        positions = self._positions()
        displacements = np.linalg.norm(positions - initial_positions, axis=1)
        non_target = np.asarray([item != target_id for item in self._block_ids])
        current_height = float(np.max(positions[non_target, 2])) if np.any(non_target) else 0.0
        rotations = self._env.data.xmat[self._body_ids].reshape(-1, 3, 3)
        tilt = np.degrees(np.arccos(np.clip(rotations[:, 2, 2], -1.0, 1.0)))
        return {
            "non_target_max_displacement": float(np.max(displacements[non_target], initial=0.0)),
            "non_target_blocks_over_20mm": int(
                np.count_nonzero(non_target & (displacements > 0.020))
            ),
            "tower_height_loss": max(0.0, float(initial_height - current_height)),
            "max_tilt_deg": float(np.max(tilt[non_target], initial=0.0)),
        }

    @staticmethod
    def _structural_collapse(measure: Mapping[str, float]) -> bool:
        return bool(
            measure["tower_height_loss"] > 0.020
            or measure["max_tilt_deg"] > 45.0
            or measure["non_target_blocks_over_20mm"] >= 3
        )

    def _target_lost(self, target_id: int, initial_target: np.ndarray, axis: np.ndarray) -> bool:
        target = self._env.data.xpos[self._env.blocks[target_id].body_id]
        clearance = float(np.dot(target - initial_target, axis))
        length = float(self._public_prior["block_dimensions_m"][0])
        return bool(clearance < -0.5 * length or target[2] < -0.020)

    def _target_friction_ratio(self, target_id: int) -> float:
        ratio = 0.0
        for contact in self._observe_contacts():
            if target_id not in (contact.block_a, contact.block_b):
                continue
            if contact.normal_force > 1.0e-12:
                ratio = max(ratio, contact.tangent_force / contact.normal_force)
        return float(ratio)

    def _directed_axis(self, block_id: int, direction: int) -> np.ndarray:
        item = self._env.blocks[block_id]
        axis = np.array(self._env.data.xmat[item.body_id].reshape(3, 3)[:, 0], copy=True)
        axis[2] = 0.0
        norm = float(np.linalg.norm(axis))
        if norm < 1.0e-12:
            axis = np.array([1.0, 0.0, 0.0])
        else:
            axis /= norm
        return axis * direction

    @staticmethod
    def _validate_direction(direction: int) -> int:
        if isinstance(direction, bool) or not isinstance(direction, (int, np.integer)):
            raise TypeError("direction must be an integer")
        if int(direction) not in (-1, 1):
            raise ValueError("direction must be -1 or 1")
        return int(direction)

    def _validate_block_id(self, block_id: int) -> int:
        if isinstance(block_id, bool) or not isinstance(block_id, (int, np.integer)):
            raise TypeError("block_id must be an integer")
        resolved = int(block_id)
        if not 0 <= resolved < len(self._block_ids):
            raise ValueError(f"block_id must be in [0, {len(self._block_ids) - 1}]")
        return resolved

    def execute_probe(
        self,
        action: ProbeAction,
        max_target_displacement: float = 0.010,
    ) -> ProbeResult:
        if not isinstance(action, ProbeAction):
            raise TypeError("action must be a ProbeAction")
        target_id = self._validate_block_id(action.block_id)
        direction = self._validate_direction(action.direction)
        if not math.isfinite(action.peak_force) or action.peak_force <= 0:
            raise ValueError("peak_force must be finite and positive")
        if not math.isfinite(action.duration) or action.duration <= 0:
            raise ValueError("duration must be finite and positive")
        if not math.isfinite(max_target_displacement) or max_target_displacement <= 0:
            raise ValueError("max_target_displacement must be finite and positive")

        axis = self._directed_axis(target_id, direction)
        initial_positions = self._positions()
        initial_target = initial_positions[target_id].copy()
        initial_height = float(np.max(np.delete(initial_positions[:, 2], target_id)))
        timestep = float(self._env.model.opt.timestep)
        steps = int(math.ceil(action.duration / timestep))
        elapsed = 0.0
        slip_force = None
        max_observed_displacement = 0.0
        max_friction_ratio = 0.0
        max_other = 0.0
        max_height_loss = 0.0
        max_tilt = 0.0
        aborted = False
        safety_violation = False
        structural_collapse = False

        for index in range(steps):
            force_magnitude = float(action.peak_force) * (index + 1) / steps
            self._env.clear_wrenches()
            self._env.apply_extraction_wrench(target_id, axis * force_magnitude)
            self._env.step(1)
            elapsed = float((index + 1) * timestep)
            if not self.is_finite():
                aborted = True
                break
            measure = self._measure(initial_positions, target_id, initial_height)
            max_other = max(max_other, measure["non_target_max_displacement"])
            max_height_loss = max(max_height_loss, measure["tower_height_loss"])
            max_tilt = max(max_tilt, measure["max_tilt_deg"])
            max_friction_ratio = max(max_friction_ratio, self._target_friction_ratio(target_id))
            target_position = self._env.data.xpos[self._env.blocks[target_id].body_id]
            displacement = float(np.dot(target_position - initial_target, axis))
            max_observed_displacement = max(max_observed_displacement, displacement)
            if slip_force is None and displacement >= 0.001:
                slip_force = force_magnitude
            safety_violation = (
                safety_violation
                or displacement > max_target_displacement
                or max_other > 0.015
            )
            structural_collapse = structural_collapse or self._structural_collapse(measure)
            if safety_violation or structural_collapse:
                aborted = True
                break

        self._env.clear_wrenches()
        self._env.settle(0.2)
        if self.is_finite():
            measure = self._measure(initial_positions, target_id, initial_height)
            max_other = max(max_other, measure["non_target_max_displacement"])
            max_height_loss = max(max_height_loss, measure["tower_height_loss"])
            max_tilt = max(max_tilt, measure["max_tilt_deg"])
            safety_violation = safety_violation or max_other > 0.015
            structural_collapse = structural_collapse or self._structural_collapse(measure)
        else:
            aborted = True

        result = ProbeResult(
            block_id=target_id,
            direction=direction,
            peak_force=float(action.peak_force),
            duration=elapsed,
            slip_force=slip_force,
            max_target_displacement=float(max_observed_displacement),
            max_friction_ratio=float(max_friction_ratio),
            aborted=bool(aborted or safety_violation or structural_collapse),
            collapse=bool(structural_collapse),
            safety_violation=bool(safety_violation),
            structural_collapse=bool(structural_collapse),
        )
        self._last_probe = result
        self._done = self._done or structural_collapse
        return result

    def execute_extraction(
        self,
        action: ExtractAction,
        max_seconds: float = 8.0,
        safety_displacement: float = 0.015,
    ) -> dict[str, Any]:
        if not isinstance(action, ExtractAction):
            raise TypeError("action must be an ExtractAction")
        target_id = self._validate_block_id(action.block_id)
        direction = self._validate_direction(action.direction)
        if not math.isfinite(action.target_speed) or action.target_speed <= 0:
            raise ValueError("target_speed must be finite and positive")
        if not math.isfinite(action.lift_fraction) or action.lift_fraction < 0:
            raise ValueError("lift_fraction must be finite and non-negative")
        if not math.isfinite(action.max_force) or action.max_force <= 0:
            raise ValueError("max_force must be finite and positive")
        if not math.isfinite(max_seconds) or max_seconds <= 0:
            raise ValueError("max_seconds must be finite and positive")
        if not math.isfinite(safety_displacement) or safety_displacement <= 0:
            raise ValueError("safety_displacement must be finite and positive")

        axis = self._directed_axis(target_id, direction)
        initial_positions = self._positions()
        initial_target = initial_positions[target_id].copy()
        initial_height = float(np.max(np.delete(initial_positions[:, 2], target_id)))
        start_time = float(self._env.data.time)
        timestep = float(self._env.model.opt.timestep)
        length = float(self._public_prior["block_dimensions_m"][0])
        nominal_mass = float(self._public_prior["nominal_mass_kg"])
        lift_force = float(action.lift_fraction) * nominal_mass * 9.81
        target_body = self._env.blocks[target_id].body_id
        target_dof = int(self._env.model.body_dofadr[target_body])
        steps = int(math.ceil(max_seconds / timestep))
        extracted = False
        safety_violation = False
        structural_collapse = False
        target_lost = False
        timeout = False
        stuck = False
        harness_error = False
        non_finite = False
        failure_reason = "timeout"
        extraction_time = 0.0
        target_clearance = 0.0
        non_target_max = 0.0
        height_loss = 0.0
        max_tilt = 0.0
        peak_force = 0.0
        peak_friction_ratio = 0.0

        try:
            for _ in range(steps):
                velocity = self._env.data.qvel[target_dof : target_dof + 3]
                signed_speed = float(np.dot(velocity, axis))
                force_magnitude = float(
                    np.clip(
                        120.0 * (action.target_speed - signed_speed),
                        -action.max_force,
                        action.max_force,
                    )
                )
                force = axis * force_magnitude
                force[2] += lift_force
                norm = float(np.linalg.norm(force))
                if norm > action.max_force:
                    force *= float(action.max_force) / norm
                final_force_norm = float(np.linalg.norm(force))
                if not math.isfinite(final_force_norm) or final_force_norm > action.max_force + 1.0e-12:
                    raise RuntimeError("extraction force exceeded its 3D norm limit")
                self._env.clear_wrenches()
                self._env.apply_extraction_wrench(target_id, force)
                self._env.step(1)
                if not self.is_finite():
                    non_finite = True
                    failure_reason = "non_finite"
                    break

                measure = self._measure(initial_positions, target_id, initial_height)
                non_target_max = max(non_target_max, measure["non_target_max_displacement"])
                height_loss = max(height_loss, measure["tower_height_loss"])
                max_tilt = max(max_tilt, measure["max_tilt_deg"])
                peak_force = max(peak_force, final_force_norm)
                peak_friction_ratio = max(
                    peak_friction_ratio, self._target_friction_ratio(target_id)
                )
                target_position = self._env.data.xpos[target_body]
                clearance = float(np.dot(target_position - initial_target, axis))
                target_clearance = max(target_clearance, clearance)
                safety_violation = safety_violation or non_target_max > safety_displacement
                structural_collapse = structural_collapse or self._structural_collapse(measure)
                target_lost = target_lost or self._target_lost(target_id, initial_target, axis)
                if structural_collapse:
                    failure_reason = "structural_collapse"
                    break
                if safety_violation:
                    failure_reason = "safety_violation"
                    break
                if target_lost:
                    failure_reason = "target_lost"
                    break
                if clearance >= 1.1 * length:
                    extracted = True
                    extraction_time = float(self._env.data.time - start_time)
                    failure_reason = ""
                    break
            else:
                timeout = True
                stuck = target_clearance <= 0.001
                failure_reason = "stuck" if stuck else "timeout"
        except Exception:
            harness_error = True
            failure_reason = "harness_error"

        self._env.clear_wrenches()
        final_clearance = float(
            np.dot(self._env.data.xpos[target_body] - initial_target, axis)
        )
        if not math.isfinite(final_clearance):
            final_clearance = 0.0
            non_finite = True
            failure_reason = "non_finite"
        target_clearance = max(target_clearance, final_clearance)
        success = bool(
            extracted
            and not safety_violation
            and not structural_collapse
            and not target_lost
            and not harness_error
            and not non_finite
        )
        if success:
            if target_id not in self._extracted:
                self._extracted.append(target_id)
        else:
            failure_reason = failure_reason or "not_extracted"
        self._done = self._done or structural_collapse or harness_error or non_finite
        return {
            "success": success,
            "safety_violation": bool(safety_violation),
            "structural_collapse": bool(structural_collapse),
            "target_lost": bool(target_lost),
            "stuck": bool(stuck),
            "timeout": bool(timeout),
            "harness_error": bool(harness_error),
            "non_finite": bool(non_finite),
            "collapse": bool(structural_collapse),
            "target_extracted": bool(extracted),
            "target_clearance": float(target_clearance),
            "final_target_clearance": float(final_clearance),
            "non_target_max_displacement": float(non_target_max),
            "tower_height_loss": float(height_loss),
            "max_tilt_deg": float(max_tilt),
            "extraction_time": float(extraction_time),
            "sim_time": float(self._env.data.time - start_time),
            "failure_reason": failure_reason,
            "peak_force": float(peak_force),
            "peak_friction_ratio": float(peak_friction_ratio),
        }
