from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from jengalab.benchmark import (
    BenchmarkRunner,
    Scenario,
    _axis_from_state,
    _tilt_deg,
    generate_scenarios,
    run_episode,
)
from jengalab.policies import (
    ExtractionCommand,
    GatedStaticComPolicy,
    Policy,
    StaticComPolicy,
    SupportAwarePolicy,
)


class FixedPolicy(Policy):
    name = "fixed"

    def __init__(self, block_id: int = 0, abort: float | None = None):
        self.block_id = block_id
        self.abort = abort

    def choose(self, env, rng):
        del env, rng
        return ExtractionCommand(
            self.block_id,
            target_speed=0.03,
            lift_fraction=0.0,
            max_force=5.0,
            safety_abort_displacement=self.abort,
        )


class FakeEnv:
    def __init__(self, move_target: float = 0.003, move_other: float = 0.0):
        self.config = SimpleNamespace(block_length=0.075, block_mass=0.02, timestep=0.002)
        self.block_ids = list(range(3))
        self.positions = [np.array([0.0, 0.0, 0.1]), np.array([0.1, 0.0, 0.1]), np.array([0.2, 0.0, 0.1])]
        self.initial_positions = [p.copy() for p in self.positions]
        self.move_target = move_target
        self.move_other = move_other
        self.wrench = None

    def reset(self, **kwargs):
        self.positions = [p.copy() for p in self.initial_positions]
        self.wrench = None

    def settle(self, seconds):
        del seconds

    def get_block_state(self, block_id):
        return {
            "block_id": block_id,
            "position": self.positions[block_id].copy(),
            "quaternion": [1.0, 0.0, 0.0, 0.0],
            "linear_velocity": np.zeros(3),
            "mass": 0.02,
            "layer": 0,
        }

    def apply_extraction_wrench(self, block_id, force, torque_xyz=None):
        del torque_xyz
        self.wrench = (block_id, np.asarray(force, dtype=float))

    def step(self, n=1):
        del n
        if self.wrench is None:
            return
        block_id, force = self.wrench
        del force
        if block_id == 0:
            self.positions[0] += np.array([self.move_target, 0.0, 0.0])
        if self.move_other:
            self.positions[1] += np.array([self.move_other, 0.0, 0.0])

    def clear_wrenches(self):
        self.wrench = None

    def is_finite(self):
        return all(np.isfinite(position).all() for position in self.positions)


def scenario() -> Scenario:
    return Scenario("dev-nominal-10000", 10000, "dev", "nominal", 0.0, 0.5, 0.0)


def test_generate_scenarios_is_deterministic_and_split_safe():
    first = generate_scenarios("test", 6, 20000)
    second = generate_scenarios("test", 6, 20000)
    assert first == second
    assert len(first) == 6
    assert {item.split for item in first} == {"test"}
    assert {item.difficulty for item in first} == {"nominal", "uncertain", "perturbed"}
    assert min(item.seed for item in first) >= 20000


def test_episode_success_after_physical_clearance():
    result = run_episode(FakeEnv(move_target=0.003), scenario(), FixedPolicy())
    assert result.success
    assert result.target_extracted
    assert not result.collapse
    assert result.target_clearance >= 0.0825
    assert result.failure_reason == ""


def test_episode_detects_collapse():
    result = run_episode(FakeEnv(move_target=0.003, move_other=0.03), scenario(), FixedPolicy())
    assert not result.success
    assert result.collapse
    assert result.failure_reason == "collapse"


def test_episode_safety_abort_precedes_collapse():
    result = run_episode(
        FakeEnv(move_target=0.003, move_other=0.01),
        scenario(),
        FixedPolicy(abort=0.005),
    )
    assert not result.success
    assert not result.collapse
    assert result.failure_reason == "safety_abort"


def test_episode_timeout_when_block_does_not_move():
    result = run_episode(FakeEnv(move_target=0.0), scenario(), FixedPolicy(), max_seconds=0.02)
    assert not result.success
    assert not result.target_extracted
    assert result.failure_reason == "timeout"


def test_static_com_policy_forwards_conservative_gate():
    command = StaticComPolicy(
        target_speed=0.01,
        lift_fraction=0.20,
        max_force=2.0,
        safety_abort_displacement=0.010,
    ).choose(FakeEnv(), np.random.default_rng(0))
    assert command.target_speed == 0.01
    assert command.lift_fraction == 0.20
    assert command.max_force == 2.0
    assert command.safety_abort_displacement == 0.010


def test_gated_static_com_uses_dev_calibrated_threshold():
    command = GatedStaticComPolicy().choose(FakeEnv(), np.random.default_rng(0))
    assert command.safety_abort_displacement == 0.015
    assert command.target_speed == 0.02
    assert command.lift_fraction == 0.35
    assert command.max_force == 3.0


def test_support_aware_policy_uses_early_gate():
    command = SupportAwarePolicy(abort_displacement=0.007).choose(
        FakeEnv(), np.random.default_rng(0)
    )
    assert command.safety_abort_displacement == 0.007
    assert command.target_speed == 0.01
    assert command.max_force == 2.0


def test_mujoco_wxyz_quaternion_order_for_axis_and_tilt():
    yaw_90 = {"quaternion": [np.sqrt(0.5), 0.0, 0.0, np.sqrt(0.5)]}
    np.testing.assert_allclose(_axis_from_state(yaw_90), [0.0, 1.0, 0.0], atol=1e-12)
    assert _tilt_deg(yaw_90) == 0.0
    side_lying = {"quaternion": [np.sqrt(0.5), np.sqrt(0.5), 0.0, 0.0]}
    assert _tilt_deg(side_lying) == 90.0


def test_runner_appends_raw_jsonl(tmp_path: Path, monkeypatch):
    from jengalab.policies import POLICY_REGISTRY

    monkeypatch.setitem(POLICY_REGISTRY, "fixed", FixedPolicy)
    output = tmp_path / "results.jsonl"
    runner = BenchmarkRunner(lambda _: FakeEnv(move_target=0.003), output)
    results = runner.run([scenario()], ["fixed"], limit=1)
    assert len(results) == 1
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows[0]["success"] is True
    assert rows[0]["scenario_id"] == "dev-nominal-10000"
