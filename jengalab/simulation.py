"""Configurable, deterministic 54-block Jenga rigid-body environment.

All lengths are metres, masses kilograms, and times seconds.  MuJoCo's
``xfrc_applied`` is used for policy wrenches, so extraction is simulated rather
than animated.  The shipped contact and material values are provisional.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from pathlib import Path
from typing import Any, Mapping

import mujoco
import numpy as np
import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "configs" / "physics_default.yaml"


def _finite_tuple(value: Any, length: int, name: str) -> tuple[float, ...]:
    array = np.asarray(value, dtype=float)
    if array.shape != (length,) or not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must contain {length} finite numbers")
    return tuple(float(item) for item in array)


@dataclass(frozen=True)
class ContactConfig:
    """MuJoCo contact parameters shared by blocks and the table plane."""

    condim: int = 3
    friction: float = 0.55
    torsion_friction: float = 0.005
    rolling_friction: float = 0.0001
    solref: tuple[float, float] = (0.02, 1.0)
    solimp: tuple[float, float, float, float, float] = (0.9, 0.95, 0.001, 0.5, 2.0)
    margin_m: float = 0.0
    gap_m: float = 0.0

    def validate(self) -> None:
        if self.condim not in (1, 3, 4, 6):
            raise ValueError("contact.condim must be one of 1, 3, 4, or 6")
        values = (self.friction, self.torsion_friction, self.rolling_friction)
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError("contact friction coefficients must be finite and non-negative")
        _finite_tuple(self.solref, 2, "contact.solref")
        _finite_tuple(self.solimp, 5, "contact.solimp")
        if any(not math.isfinite(value) or value < 0 for value in (self.margin_m, self.gap_m)):
            raise ValueError("contact margin and gap must be finite and non-negative")
        if self.solref[0] <= 0 or self.solimp[0] <= 0 or self.solimp[1] <= 0:
            raise ValueError("contact solref/solimp time constants must be positive")


@dataclass(frozen=True)
class PhysicsConfig:
    """Integrator and solver settings passed to MuJoCo's MJCF option element."""

    timestep_s: float = 0.001
    gravity_mps2: tuple[float, float, float] = (0.0, 0.0, -9.81)
    integrator: str = "Euler"
    solver: str = "Newton"
    solver_iterations: int = 100
    solver_tolerance: float = 1.0e-10
    contact: ContactConfig = ContactConfig()

    def validate(self) -> None:
        if not math.isfinite(self.timestep_s) or self.timestep_s <= 0:
            raise ValueError("physics.timestep_s must be finite and positive")
        _finite_tuple(self.gravity_mps2, 3, "physics.gravity_mps2")
        solver = {"pgs": "PGS", "cg": "CG", "newton": "Newton"}.get(
            self.solver.lower(), self.solver
        )
        if solver not in {"PGS", "CG", "Newton"}:
            raise ValueError("physics.solver must be PGS, CG, or Newton")
        integrator = {"euler": "Euler", "rk4": "RK4", "implicit": "implicit"}.get(
            self.integrator.lower(), self.integrator
        )
        if integrator not in {"Euler", "RK4", "implicit"}:
            raise ValueError("physics.integrator must be Euler, RK4, or implicit")
        if not isinstance(self.solver_iterations, int) or self.solver_iterations <= 0:
            raise ValueError("physics.solver_iterations must be a positive integer")
        if not math.isfinite(self.solver_tolerance) or self.solver_tolerance <= 0:
            raise ValueError("physics.solver_tolerance must be finite and positive")
        self.contact.validate()

    def canonical(self) -> "PhysicsConfig":
        solver = {"pgs": "PGS", "cg": "CG", "newton": "Newton"}.get(
            self.solver.lower(), self.solver
        )
        integrator = {"euler": "Euler", "rk4": "RK4", "implicit": "implicit"}.get(
            self.integrator.lower(), self.integrator
        )
        return PhysicsConfig(
            self.timestep_s,
            self.gravity_mps2,
            integrator,
            solver,
            self.solver_iterations,
            self.solver_tolerance,
            self.contact,
        )


@dataclass(frozen=True)
class BlockConfig:
    """Geometry and construction settings for the fixed 18-by-3 tower."""

    dimensions_m: tuple[float, float, float] = (0.075, 0.025, 0.015)
    mass_kg: float = 0.020
    layers: int = 18
    blocks_per_layer: int = 3
    layer_gap_m: float = 0.0001
    in_layer_gap_m: float = 0.0002

    def validate(self) -> None:
        if any(value <= 0 for value in _finite_tuple(self.dimensions_m, 3, "blocks.dimensions_m")):
            raise ValueError("block dimensions must be positive")
        if not math.isfinite(self.mass_kg) or self.mass_kg <= 0:
            raise ValueError("blocks.mass_kg must be finite and positive")
        if self.layers != 18 or self.blocks_per_layer != 3:
            raise ValueError("this environment requires exactly 18 layers of 3 blocks")
        if any(
            not math.isfinite(value) or value < 0
            for value in (self.layer_gap_m, self.in_layer_gap_m)
        ):
            raise ValueError("construction gaps must be finite and non-negative")


@dataclass(frozen=True)
class InitialStateConfig:
    position_perturbation_m: float = 0.0
    rotation_perturbation_rad: float = 0.0

    def validate(self) -> None:
        if any(
            not math.isfinite(value) or value < 0
            for value in (self.position_perturbation_m, self.rotation_perturbation_rad)
        ):
            raise ValueError("initial perturbations must be finite and non-negative")


@dataclass(frozen=True)
class RandomizationConfig:
    """Seeded multiplicative mass and additive friction randomization."""

    mass_relative_std: float = 0.0
    friction_std: float = 0.0
    friction_min: float = 0.05
    friction_max: float = 1.5

    def validate(self) -> None:
        values = (
            self.mass_relative_std,
            self.friction_std,
            self.friction_min,
            self.friction_max,
        )
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError("randomization values must be finite and non-negative")
        if self.friction_min > self.friction_max:
            raise ValueError("randomization.friction_min cannot exceed friction_max")


@dataclass(frozen=True)
class TableConfig:
    size_m: tuple[float, float, float] = (2.0, 2.0, 0.1)
    visual_size_m: tuple[float, float, float] = (1.0, 1.0, 0.04)

    def validate(self) -> None:
        if any(value <= 0 for value in _finite_tuple(self.size_m, 3, "table.size_m")):
            raise ValueError("table size must be positive")
        if any(value <= 0 for value in _finite_tuple(self.visual_size_m, 3, "table.visual_size_m")):
            raise ValueError("table visual size must be positive")


@dataclass(frozen=True)
class JengaConfig:
    """Complete immutable environment configuration."""

    physics: PhysicsConfig = PhysicsConfig()
    blocks: BlockConfig = BlockConfig()
    initial_state: InitialStateConfig = InitialStateConfig()
    randomization: RandomizationConfig = RandomizationConfig()
    table: TableConfig = TableConfig()

    def validate(self) -> None:
        self.physics.validate()
        self.blocks.validate()
        self.initial_state.validate()
        self.randomization.validate()
        self.table.validate()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _config_from_mapping(raw: Mapping[str, Any]) -> JengaConfig:
    physics = dict(raw.get("physics", {}))
    contact = dict(physics.pop("contact", {}))
    if "gravity" in physics:
        physics["gravity_mps2"] = physics.pop("gravity")
    if "timestep" in physics:
        physics["timestep_s"] = physics.pop("timestep")
    blocks = dict(raw.get("blocks", {}))
    if "dimensions" in blocks:
        blocks["dimensions_m"] = blocks.pop("dimensions")
    if "mass" in blocks:
        blocks["mass_kg"] = blocks.pop("mass")
    initial = dict(raw.get("initial_state", {}))
    randomization = dict(raw.get("randomization", {}))
    table = dict(raw.get("table", {}))
    config = JengaConfig(
        physics=PhysicsConfig(contact=ContactConfig(**contact), **physics),
        blocks=BlockConfig(**blocks),
        initial_state=InitialStateConfig(**initial),
        randomization=RandomizationConfig(**randomization),
        table=TableConfig(**table),
    )
    config.validate()
    return config


def load_config(path: str | Path | Mapping[str, Any] | JengaConfig | None = None) -> JengaConfig:
    """Load YAML/dict configuration, or return the provisional defaults."""

    if isinstance(path, JengaConfig):
        path.validate()
        return path
    if path is None:
        raw: Mapping[str, Any] = yaml.safe_load(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    elif isinstance(path, Mapping):
        raw = path
    else:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ValueError("configuration root must be a mapping")
    return _config_from_mapping(raw)


@dataclass(frozen=True)
class BlockMetadata:
    block_id: int
    name: str
    body_id: int
    body_name: str
    geom_id: int
    geom_name: str
    layer: int
    slot: int
    long_axis: str
    initial_position: tuple[float, float, float]
    initial_quaternion: tuple[float, float, float, float]


@dataclass(frozen=True)
class LayerMetadata:
    layer: int
    long_axis: str
    block_ids: tuple[int, int, int]
    center_z_m: float


def block_id(value: int | str | np.integer) -> int:
    """Resolve a stable integer id or a ``b###`` name to an integer id."""

    if isinstance(value, (int, np.integer)) and not isinstance(value, bool):
        resolved = int(value)
    elif isinstance(value, str):
        if not value.startswith("b") or not value[1:].isdigit():
            raise ValueError(f"unknown block name: {value!r}")
        resolved = int(value[1:])
    else:
        raise TypeError("block id must be an integer or b### name")
    if not 0 <= resolved < 54:
        raise ValueError(f"block id must be in [0, 53], got {resolved}")
    return resolved


def _axis_angle_quaternion(axis: np.ndarray, angle: float) -> np.ndarray:
    axis = axis / max(float(np.linalg.norm(axis)), 1.0e-15)
    half = 0.5 * angle
    return np.concatenate(([math.cos(half)], axis * math.sin(half)))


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


class JengaEnvironment:
    """A policy-facing MuJoCo environment containing one 54-block Jenga tower."""

    def __init__(self, config: str | Path | Mapping[str, Any] | JengaConfig | None = None):
        self.config = load_config(config)
        self.physics = self.config.physics.canonical()
        self.model: mujoco.MjModel = mujoco.MjModel.from_xml_string(self._build_mjcf())
        self.data: mujoco.MjData = mujoco.MjData(self.model)
        self._configure_metadata()
        self._wrenches: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        self.reset(seed=0)

    def _build_mjcf(self) -> str:
        cfg = self.config
        length, width, height = cfg.blocks.dimensions_m
        contact = cfg.physics.contact
        gravity = " ".join(repr(value) for value in self.physics.gravity_mps2)
        solref = " ".join(repr(value) for value in contact.solref)
        solimp = " ".join(repr(value) for value in contact.solimp)
        friction = f"{contact.friction} {contact.torsion_friction} {contact.rolling_friction}"
        plane_size = " ".join(repr(value) for value in cfg.table.size_m)
        visual_size = " ".join(repr(value) for value in cfg.table.visual_size_m)
        lines = [
            '<?xml version="1.0" encoding="utf-8"?>',
            '<mujoco model="jenga54">',
            (
                f'<option timestep="{self.physics.timestep_s}" gravity="{gravity}" '
                f'integrator="{self.physics.integrator}" solver="{self.physics.solver}" '
                f'iterations="{self.physics.solver_iterations}" '
                f'tolerance="{self.physics.solver_tolerance}"/>'
            ),
            '<default>',
            (
                f'<geom condim="{contact.condim}" friction="{friction}" '
                f'solref="{solref}" solimp="{solimp}" margin="{contact.margin_m}" '
                f'gap="{contact.gap_m}"/>'
            ),
            '</default>',
            '<worldbody>',
            '<light pos="0 0 0.8" dir="0 0 -1" diffuse="0.8 0.8 0.8"/>',
            (
                f'<geom name="table_plane" type="plane" size="{plane_size}" '
                'rgba="0.45 0.30 0.16 1"/>'
            ),
            (
                f'<geom name="table_visual" type="box" size="{visual_size}" '
                f'pos="0 0 {-cfg.table.visual_size_m[2] - 0.0005}" '
                'contype="0" conaffinity="0" group="2" rgba="0.32 0.21 0.12 1"/>'
            ),
        ]
        for layer in range(cfg.blocks.layers):
            center_z = 0.5 * height + layer * (height + cfg.blocks.layer_gap_m)
            yaw = 0.0 if layer % 2 == 0 else 0.5 * math.pi
            quat = _axis_angle_quaternion(np.array([0.0, 0.0, 1.0]), yaw)
            for slot in range(cfg.blocks.blocks_per_layer):
                block = layer * cfg.blocks.blocks_per_layer + slot
                offset = (slot - 1) * (width + cfg.blocks.in_layer_gap_m)
                if layer % 2 == 0:
                    position = (0.0, offset, center_z)
                    long_axis = "x"
                else:
                    position = (offset, 0.0, center_z)
                    long_axis = "y"
                quat_text = " ".join(repr(float(value)) for value in quat)
                pos_text = " ".join(repr(float(value)) for value in position)
                size_text = f"{length / 2} {width / 2} {height / 2}"
                lines.extend(
                    [
                        f'<body name="b{block:03d}" pos="{pos_text}" quat="{quat_text}">',
                        f'<freejoint name="j_b{block:03d}"/>',
                        (
                            f'<geom name="g_b{block:03d}" type="box" size="{size_text}" '
                            f'mass="{cfg.blocks.mass_kg}" rgba="0.72 0.48 0.22 1"/>'
                        ),
                        '</body>',
                    ]
                )
        lines.extend(['</worldbody>', '</mujoco>'])
        return "\n".join(lines)

    def _configure_metadata(self) -> None:
        cfg = self.config.blocks
        block_metadata: list[BlockMetadata] = []
        layers: list[LayerMetadata] = []
        length, width, height = cfg.dimensions_m
        for layer in range(cfg.layers):
            ids: list[int] = []
            center_z = 0.5 * height + layer * (height + cfg.layer_gap_m)
            for slot in range(cfg.blocks_per_layer):
                block = layer * cfg.blocks_per_layer + slot
                name = f"b{block:03d}"
                body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, name)
                geom_name = f"g_b{block:03d}"
                geom_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, geom_name)
                if body_id < 0 or geom_id < 0:
                    raise RuntimeError(f"failed to resolve ids for {name}")
                yaw = 0.0 if layer % 2 == 0 else 0.5 * math.pi
                quat = _axis_angle_quaternion(np.array([0.0, 0.0, 1.0]), yaw)
                offset = (slot - 1) * (width + cfg.in_layer_gap_m)
                position = (
                    (0.0, offset, center_z) if layer % 2 == 0 else (offset, 0.0, center_z)
                )
                block_metadata.append(
                    BlockMetadata(
                        block,
                        name,
                        body_id,
                        name,
                        geom_id,
                        geom_name,
                        layer,
                        slot,
                        "x" if layer % 2 == 0 else "y",
                        position,
                        tuple(float(value) for value in quat),
                    )
                )
                ids.append(block)
            layers.append(
                LayerMetadata(layer, "x" if layer % 2 == 0 else "y", tuple(ids), center_z)
            )
        self.blocks = tuple(block_metadata)
        self.layers = tuple(layers)
        self.block_ids = tuple(item.block_id for item in self.blocks)
        self.body_ids = tuple(item.body_id for item in self.blocks)
        self.geom_ids = tuple(item.geom_id for item in self.blocks)
        self.body_id_to_block = {item.body_id: item.block_id for item in self.blocks}
        self._initial_qpos = np.zeros(self.model.nq, dtype=float)
        for item in self.blocks:
            joint_id = mujoco.mj_name2id(
                self.model, mujoco.mjtObj.mjOBJ_JOINT, f"j_b{item.block_id:03d}"
            )
            address = self.model.jnt_qposadr[joint_id]
            self._initial_qpos[address : address + 3] = item.initial_position
            self._initial_qpos[address + 3 : address + 7] = item.initial_quaternion
        self._initial_positions = np.array([item.initial_position for item in self.blocks])
        self._base_body_mass = self.model.body_mass[np.asarray(self.body_ids)].copy()
        self._base_body_inertia = self.model.body_inertia[np.asarray(self.body_ids)].copy()

    def reset(
        self,
        seed: int = 0,
        *,
        perturb: bool | None = None,
        randomize: bool | None = None,
    ) -> dict[str, Any]:
        """Reset to the canonical stack and return initial tower metrics.

        The seed controls both pose perturbation and material randomization.  The
        model is compiled once; reset updates MuJoCo model arrays in place and
        recomputes derived constants with ``mj_setConst``.
        """

        if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
            raise TypeError("seed must be an integer")
        rng = np.random.default_rng(int(seed))
        perturb = self.config.initial_state.position_perturbation_m > 0 or (
            self.config.initial_state.rotation_perturbation_rad > 0
        ) if perturb is None else perturb
        randomize = (
            self.config.randomization.mass_relative_std > 0
            or self.config.randomization.friction_std > 0
        ) if randomize is None else randomize
        body_array = np.asarray(self.body_ids)
        geom_array = np.asarray(self.geom_ids)
        self.model.body_mass[body_array] = self._base_body_mass
        self.model.body_inertia[body_array] = self._base_body_inertia
        base_friction = np.array(
            [
                self.config.physics.contact.friction,
                self.config.physics.contact.torsion_friction,
                self.config.physics.contact.rolling_friction,
            ]
        )
        self.model.geom_friction[geom_array] = base_friction
        if randomize:
            mass_factors = 1.0 + rng.normal(
                0.0, self.config.randomization.mass_relative_std, len(self.block_ids)
            )
            mass_factors = np.maximum(mass_factors, 1.0e-6)
            self.model.body_mass[body_array] = self._base_body_mass * mass_factors
            self.model.body_inertia[body_array] = self._base_body_inertia * mass_factors[:, None]
            frictions = self.model.geom_friction[self.geom_ids, 0]
            frictions = frictions + rng.normal(
                0.0, self.config.randomization.friction_std, len(frictions)
            )
            self.model.geom_friction[self.geom_ids, 0] = np.clip(
                frictions,
                self.config.randomization.friction_min,
                self.config.randomization.friction_max,
            )
        mujoco.mj_setConst(self.model, self.data)
        mujoco.mj_resetData(self.model, self.data)
        self.clear_wrenches()
        self.data.qpos[:] = self._initial_qpos
        if perturb:
            position_amplitude = self.config.initial_state.position_perturbation_m
            rotation_amplitude = self.config.initial_state.rotation_perturbation_rad
            for item in self.blocks:
                joint_id = mujoco.mj_name2id(
                    self.model, mujoco.mjtObj.mjOBJ_JOINT, f"j_b{item.block_id:03d}"
                )
                address = self.model.jnt_qposadr[joint_id]
                noise = rng.uniform(-position_amplitude, position_amplitude, 3)
                noise[2] = rng.uniform(0.0, position_amplitude)
                self.data.qpos[address : address + 3] += noise
                axis = rng.normal(size=3)
                angle = rng.uniform(-rotation_amplitude, rotation_amplitude)
                rotation = _axis_angle_quaternion(axis, angle)
                self.data.qpos[address + 3 : address + 7] = _quaternion_multiply(
                    self.data.qpos[address + 3 : address + 7], rotation
                )
        self.data.qvel[:] = 0.0
        self.data.time = 0.0
        mujoco.mj_forward(self.model, self.data)
        return self.get_tower_metrics()

    def step(self, n: int = 1) -> dict[str, Any]:
        """Advance ``n`` MuJoCo steps and return current tower metrics."""

        if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 0:
            raise ValueError("n must be a non-negative integer")
        for _ in range(int(n)):
            mujoco.mj_step(self.model, self.data)
        return self.get_tower_metrics()

    def settle(self, seconds: float) -> dict[str, Any]:
        """Simulate for at least ``seconds`` using the configured timestep."""

        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("seconds must be finite and non-negative")
        steps = int(math.ceil(seconds / self.model.opt.timestep))
        return self.step(steps)

    def _resolve_block(self, value: int | str | np.integer) -> BlockMetadata:
        resolved = block_id(value)
        return self.blocks[resolved]

    def get_block_state(self, block_id: int | str | np.integer) -> dict[str, Any]:
        """Return copied world-frame pose, velocity, and applied wrench state."""

        item = self._resolve_block(block_id)
        dof = self.model.body_dofadr[item.body_id]
        return {
            "block_id": item.block_id,
            "body_id": item.body_id,
            "geom_id": item.geom_id,
            "layer": item.layer,
            "mass": float(self.model.body_mass[item.body_id]),
            "position": self.data.xpos[item.body_id].copy(),
            "quaternion": self.data.xquat[item.body_id].copy(),
            "linear_velocity": self.data.qvel[dof : dof + 3].copy(),
            "angular_velocity": self.data.qvel[dof + 3 : dof + 6].copy(),
            "applied_force": self.data.xfrc_applied[item.body_id, :3].copy(),
            "applied_torque": self.data.xfrc_applied[item.body_id, 3:].copy(),
        }

    def apply_extraction_wrench(
        self,
        block_id: int | str | np.integer,
        force_xyz: Any,
        torque_xyz: Any = None,
    ) -> None:
        """Add a persistent world-frame wrench to a block's ``xfrc_applied``.

        Calls are additive per block and persist until :meth:`clear_wrenches` or
        reset.  No body pose is modified by this method.
        """

        item = self._resolve_block(block_id)
        force = np.asarray(force_xyz, dtype=float)
        if force.shape != (3,) or not np.all(np.isfinite(force)):
            raise ValueError("force_xyz must contain three finite values")
        torque = np.zeros(3) if torque_xyz is None else np.asarray(torque_xyz, dtype=float)
        if torque.shape != (3,) or not np.all(np.isfinite(torque)):
            raise ValueError("torque_xyz must contain three finite values")
        old_force, old_torque = self._wrenches.get(item.block_id, (np.zeros(3), np.zeros(3)))
        self._wrenches[item.block_id] = (old_force + force, old_torque + torque)
        self.data.xfrc_applied[item.body_id, :3] += force
        self.data.xfrc_applied[item.body_id, 3:] += torque

    def clear_wrenches(self) -> None:
        """Clear all persistent block wrenches."""

        self._wrenches.clear()
        self.data.xfrc_applied[:] = 0.0

    @property
    def active_contacts(self) -> int:
        return int(self.data.ncon)

    def contact_summary(self) -> dict[str, Any]:
        """Count active contacts and distinct participating tower bodies."""

        bodies: set[int] = set()
        block_contacts = 0
        for index in range(self.data.ncon):
            contact = self.data.contact[index]
            for geom_id in (contact.geom1, contact.geom2):
                body_id = int(self.model.geom_bodyid[geom_id])
                if body_id in self.body_id_to_block:
                    bodies.add(body_id)
            if (
                self.model.geom_bodyid[contact.geom1] in self.body_id_to_block
                or self.model.geom_bodyid[contact.geom2] in self.body_id_to_block
            ):
                block_contacts += 1
        return {
            "active_contacts": int(self.data.ncon),
            "block_contacts": block_contacts,
            "contacting_blocks": len(bodies),
        }

    @staticmethod
    def _convex_hull(points: np.ndarray) -> np.ndarray:
        unique = np.unique(np.round(points, decimals=12), axis=0)
        if len(unique) <= 2:
            return unique
        ordered = sorted(map(tuple, unique))
        lower: list[tuple[float, float]] = []
        for point in ordered:
            while len(lower) >= 2:
                a, b = lower[-2], lower[-1]
                cross = (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (
                    point[0] - a[0]
                )
                if cross <= 1.0e-15:
                    lower.pop()
                else:
                    break
            lower.append(point)
        upper: list[tuple[float, float]] = []
        for point in reversed(ordered):
            while len(upper) >= 2:
                a, b = upper[-2], upper[-1]
                cross = (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (
                    point[0] - a[0]
                )
                if cross <= 1.0e-15:
                    upper.pop()
                else:
                    break
            upper.append(point)
        return np.asarray(lower[:-1] + upper[:-1], dtype=float)

    @staticmethod
    def _support_metrics(
        hull: np.ndarray, com_xy: np.ndarray
    ) -> tuple[float, bool, float]:
        if len(hull) < 3:
            return 0.0, False, -math.inf
        following = np.roll(hull, -1, axis=0)
        area = 0.5 * float(
            np.sum(hull[:, 0] * following[:, 1] - following[:, 0] * hull[:, 1])
        )
        if area < 0:
            area = -area
        margins: list[float] = []
        inside = True
        for start, end in zip(hull, following):
            edge = end - start
            relative = com_xy - start
            cross = edge[0] * relative[1] - edge[1] * relative[0]
            if cross < -1.0e-12:
                inside = False
            edge_length = max(float(np.linalg.norm(edge)), 1.0e-15)
            margins.append(abs(float(cross)) / edge_length)
        signed_margin = min(margins) if inside else -min(margins)
        return area, inside, signed_margin

    def _body_angles(self) -> np.ndarray:
        vertical = self.data.xmat[np.asarray(self.body_ids)].reshape(-1, 3, 3)[:, :, 2]
        cosine = np.clip(vertical[:, 2], -1.0, 1.0)
        return np.arccos(cosine)

    def get_tower_metrics(self) -> dict[str, Any]:
        """Compute COM, support-polygon proxy, tilt, and fallen-block metrics."""

        positions = self.data.xpos[np.asarray(self.body_ids)].copy()
        masses = self.model.body_mass[np.asarray(self.body_ids)]
        total_mass = float(np.sum(masses))
        com = np.sum(positions * masses[:, None], axis=0) / total_mass
        angles = self._body_angles()
        length, width, height = self.config.blocks.dimensions_m
        horizontal = np.linalg.norm(positions[:, :2] - self._initial_positions[:, :2], axis=1)
        fallen_mask = (
            (positions[:, 2] < self._initial_positions[:, 2] - height)
            | (horizontal > 0.8 * length)
            | (angles > 0.25 * math.pi)
        )
        footprint_points: list[np.ndarray] = []
        support_candidates = np.flatnonzero(
            (positions[:, 2] < 1.5 * height) & (angles < math.pi / 3.0)
        )
        for index in support_candidates:
            body_id = self.body_ids[index]
            rotation = self.data.xmat[body_id].reshape(3, 3)
            axis_x = rotation[:, 0] * (0.5 * length)
            axis_y = rotation[:, 1] * (0.5 * width)
            center = positions[index]
            footprint_points.extend(
                [
                    center[:2] + axis_x[:2] + axis_y[:2],
                    center[:2] + axis_x[:2] - axis_y[:2],
                    center[:2] - axis_x[:2] + axis_y[:2],
                    center[:2] - axis_x[:2] - axis_y[:2],
                ]
            )
        hull = self._convex_hull(np.asarray(footprint_points)) if footprint_points else np.empty((0, 2))
        support_area, com_inside_support, support_margin = self._support_metrics(hull, com[:2])
        vertical_extent = np.abs(self.data.xmat[np.asarray(self.body_ids)].reshape(-1, 3, 3)[:, 2, :])
        top_z = positions[:, 2] + vertical_extent @ np.array([0.5 * length, 0.5 * width, 0.5 * height])
        return {
            "time_s": float(self.data.time),
            "com": com,
            "total_mass_kg": total_mass,
            "support_polygon": hull,
            "support_area_m2": support_area,
            "com_inside_support": bool(com_inside_support),
            "support_margin_m": support_margin,
            "max_tilt_rad": float(np.max(angles)),
            "max_tilt_deg": float(np.degrees(np.max(angles))),
            "fallen_count": int(np.count_nonzero(fallen_mask)),
            "fallen_block_ids": tuple(int(self.block_ids[index]) for index in np.flatnonzero(fallen_mask)),
            "tower_height_m": float(np.max(top_z)),
            "active_contacts": int(self.data.ncon),
            "finite": self.is_finite(),
        }

    def get_collapse_metrics(self) -> dict[str, Any]:
        """Return explicit proxy thresholds for local damage and tower collapse."""

        metrics = self.get_tower_metrics()
        fallen_fraction = metrics["fallen_count"] / len(self.block_ids)
        positions = self.data.xpos[np.asarray(self.body_ids)]
        layer_drops = np.maximum(self._initial_positions[:, 2] - positions[:, 2], 0.0)
        max_layer_drop = float(np.max(layer_drops))
        collapse_proxy = bool(
            fallen_fraction >= 0.10
            or (
                not metrics["com_inside_support"]
                and metrics["max_tilt_rad"] > math.pi / 4.0
            )
        )
        return {
            "fallen_count": metrics["fallen_count"],
            "fallen_fraction": fallen_fraction,
            "fallen_block_ids": metrics["fallen_block_ids"],
            "max_vertical_drop_m": max_layer_drop,
            "com_horizontal_displacement_m": float(
                np.linalg.norm(metrics["com"][:2] - np.mean(self._initial_positions[:, :2], axis=0))
            ),
            "support_area_m2": metrics["support_area_m2"],
            "com_inside_support": metrics["com_inside_support"],
            "max_tilt_deg": metrics["max_tilt_deg"],
            "collapse_proxy": collapse_proxy,
        }

    def is_finite(self) -> bool:
        """Check dynamic state, applied wrenches, and randomized material arrays."""

        arrays = (
            self.data.qpos,
            self.data.qvel,
            self.data.qacc,
            self.data.xfrc_applied,
            self.model.body_mass,
            self.model.body_inertia,
            self.model.geom_friction,
        )
        return all(bool(np.all(np.isfinite(array))) for array in arrays)
