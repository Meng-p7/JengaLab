"""Leak-free observation and physical-action tests for Phase 2."""

from dataclasses import fields, is_dataclass
import json

import mujoco
import numpy as np
import pytest

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ExtractAction, ProbeAction


@pytest.fixture(scope="module")
def env():
    environment = Phase2Environment()
    environment.reset(41)
    return environment


def _walk(value):
    yield value
    if is_dataclass(value):
        for field in fields(value):
            yield from _walk(getattr(value, field.name))
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _walk(item)
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _walk(item)
    elif isinstance(value, np.ndarray):
        yield from value.flat


def _synthetic_measure(**overrides):
    measure = {
        "non_target_max_displacement": 0.0,
        "non_target_blocks_over_20mm": 0,
        "tower_height_loss": 0.0,
        "max_tilt_deg": 0.0,
    }
    measure.update(overrides)
    return measure


def test_observation_is_sanitized_and_config_is_public_only(env):
    observation = env.observe()
    payload = observation.to_dict()
    forbidden_keys = {"mass", "friction", "body_mass", "geom_friction", "model", "data", "env"}
    assert not any(isinstance(value, str) and value in forbidden_keys for value in _walk(payload))
    assert not any(
        isinstance(value, (mujoco.MjModel, mujoco.MjData, Phase2Environment))
        for value in _walk(observation)
    )
    assert not hasattr(env, "model")
    assert not hasattr(env, "data")
    assert set(env.config) == {
        "nominal_mass_kg",
        "friction_range",
        "timestep_s",
        "block_dimensions_m",
    }
    assert observation.public_prior == env.config
    assert observation.public_prior["nominal_mass_kg"] == pytest.approx(0.020)
    assert observation.public_prior["friction_range"] == [0.05, 1.5]


def test_true_material_changes_do_not_leak_into_observation(env):
    before = env.observe()
    before_payload = before.to_dict()
    body_ids = np.asarray(env._env.body_ids)
    geom_ids = np.asarray(env._env.geom_ids)
    env._env.model.body_mass[body_ids] *= 1.7
    env._env.model.body_inertia[body_ids] *= 1.7
    env._env.model.geom_friction[geom_ids, 0] = 0.9
    mujoco.mj_setConst(env._env.model, env._env.data)
    mujoco.mj_forward(env._env.model, env._env.data)

    after = env.observe()
    after_payload = after.to_dict()
    assert after.public_prior == before.public_prior
    forbidden_keys = {"mass", "friction", "body_mass", "geom_friction", "model", "data", "env"}
    assert not any(
        isinstance(value, str) and value in forbidden_keys
        for value in _walk(after_payload)
    )
    assert not any(
        isinstance(value, (mujoco.MjModel, mujoco.MjData, Phase2Environment))
        for value in _walk(after)
    )
    assert set(after_payload) == set(before_payload)
    for contact in after.contacts:
        assert np.isfinite(contact.normal_force)
        assert np.isfinite(contact.tangent_force)
        assert contact.normal_force >= 0.0
        assert contact.tangent_force >= 0.0


def test_contact_forces_are_finite_and_nonnegative(env):
    contacts = env.observe().contacts
    assert contacts
    for contact in contacts:
        assert contact.block_a >= -1
        assert contact.block_b >= -1
        assert np.isfinite(contact.normal_force)
        assert np.isfinite(contact.tangent_force)
        assert contact.normal_force >= 0.0
        assert contact.tangent_force >= 0.0
        assert np.all(np.isfinite(contact.position))


def test_probe_moves_target_and_returns_observable_response(env):
    env.reset(41)
    before = env.observe().block(51).position.copy()
    result = env.execute_probe(ProbeAction(51, 1, 0.25, 0.5))
    after = env.observe().block(51).position
    assert np.linalg.norm(after - before) > 1.0e-5
    assert result.max_target_displacement > 1.0e-5
    assert result.slip_force is not None
    assert 0.0 <= result.slip_force <= result.peak_force
    assert np.isfinite(result.max_friction_ratio)
    assert result.max_friction_ratio >= 0.0
    assert result.duration <= 0.5 + 1.0e-12
    assert result.safety_violation is True
    assert result.structural_collapse is False
    assert result.collapse == result.structural_collapse
    assert env.observe().last_probe == result


def test_lower_friction_produces_larger_probe_displacement_below_safety_limits():
    low = Phase2Environment({"physics": {"contact": {"friction": 0.3}}})
    high = Phase2Environment({"physics": {"contact": {"friction": 0.7}}})
    action = ProbeAction(51, 1, 0.12, 0.25)

    low.reset(41)
    high.reset(41)
    low_result = low.execute_probe(action)
    high_result = high.execute_probe(action)

    assert low_result.max_target_displacement > high_result.max_target_displacement
    assert low_result.max_target_displacement < 0.010
    assert high_result.max_target_displacement < 0.010
    for result in (low_result, high_result):
        assert result.safety_violation is False
        assert result.structural_collapse is False
        assert result.aborted is False


def test_probe_structural_collapse_is_separate_from_safety(env, monkeypatch):
    env.reset(41)
    monkeypatch.setattr(
        env,
        "_measure",
        lambda *args: _synthetic_measure(tower_height_loss=0.021),
    )
    result = env.execute_probe(ProbeAction(53, 1, 0.25, 0.001))
    assert result.structural_collapse is True
    assert result.safety_violation is False
    assert result.collapse == result.structural_collapse
    assert result.aborted is True


def test_extraction_succeeds_on_nominal_top_edge_block(env):
    env.reset(41)
    result = env.execute_extraction(ExtractAction(53, 1, 0.03, 0.35, 3.0))
    assert result["success"] is True
    assert result["target_extracted"] is True
    assert result["safety_violation"] is False
    assert result["structural_collapse"] is False
    assert result["collapse"] is False
    assert result["target_lost"] is False
    assert result["stuck"] is False
    assert result["timeout"] is False
    assert result["harness_error"] is False
    assert result["non_finite"] is False
    assert result["failure_reason"] == ""
    assert result["target_clearance"] >= 1.1 * 0.075
    assert result["final_target_clearance"] > 0.0
    assert result["non_target_max_displacement"] <= 0.025
    assert result["tower_height_loss"] <= 0.020
    assert result["max_tilt_deg"] <= 45.0
    assert result["extraction_time"] <= 8.0
    assert result["peak_force"] <= 3.0 + 1.0e-12
    assert result["peak_friction_ratio"] >= 0.0
    assert env.observe().extracted == (53,)


def test_randomization_substreams_are_domain_separated():
    seeds = {
        Phase2Environment._substream_seed(123, name)
        for name in ("mass", "friction", "perturbation", "policy")
    }
    assert len(seeds) == 4
    base = {
        "physics": {"contact": {"friction": 0.5}},
        "randomization": {"mass_relative_std": 0.0, "friction_std": 0.05},
        "initial_state": {"position_perturbation_m": 0.001, "rotation_perturbation_rad": 1e-5},
    }
    first = Phase2Environment(base)
    second_cfg = json.loads(json.dumps(base))
    second_cfg["randomization"]["mass_relative_std"] = 0.10
    second = Phase2Environment(second_cfg)
    first.reset(777)
    second.reset(777)
    np.testing.assert_allclose(
        first._env.model.geom_friction[np.asarray(first._env.geom_ids)],
        second._env.model.geom_friction[np.asarray(second._env.geom_ids)],
    )


def test_deterministic_reset(env):
    env.reset(123)
    first = env.observe().to_dict()
    env.settle(0.1)
    env.reset(123)
    second = env.observe().to_dict()
    assert first == second


def test_extraction_safety_abort(env):
    env.reset(41)
    result = env.execute_extraction(
        ExtractAction(51, 1, 0.03, 0.35, 3.0),
        max_seconds=1.0,
        safety_displacement=1.0e-4,
    )
    assert result["success"] is False
    assert result["target_extracted"] is False
    assert result["safety_violation"] is True
    assert result["structural_collapse"] is False
    assert result["failure_reason"] == "safety_violation"
    assert result["non_target_max_displacement"] > 1.0e-4
    assert result["collapse"] is False


def test_25mm_non_target_motion_is_safety_not_structural(env, monkeypatch):
    env.reset(41)
    monkeypatch.setattr(
        env,
        "_measure",
        lambda *args: _synthetic_measure(
            non_target_max_displacement=0.026,
            non_target_blocks_over_20mm=1,
        ),
    )
    result = env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.35, 3.0),
        max_seconds=0.001,
        safety_displacement=0.025,
    )
    assert result["safety_violation"] is True
    assert result["structural_collapse"] is False
    assert result["collapse"] is False
    assert result["failure_reason"] == "safety_violation"


@pytest.mark.parametrize(
    "measure",
    [
        _synthetic_measure(tower_height_loss=0.021),
        _synthetic_measure(max_tilt_deg=45.1),
        _synthetic_measure(
            non_target_max_displacement=0.021,
            non_target_blocks_over_20mm=3,
        ),
    ],
)
def test_structural_collapse_criteria(env, monkeypatch, measure):
    env.reset(41)
    monkeypatch.setattr(env, "_measure", lambda *args: measure)
    result = env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.35, 3.0),
        max_seconds=0.001,
        safety_displacement=0.025,
    )
    assert result["structural_collapse"] is True
    assert result["safety_violation"] is False
    assert result["collapse"] is True
    assert result["failure_reason"] == "structural_collapse"


def test_extraction_reports_harness_error(env, monkeypatch):
    env.reset(41)

    def fail_step(_steps):
        raise RuntimeError("injected harness failure")

    monkeypatch.setattr(env._env, "step", fail_step)
    result = env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.35, 3.0), max_seconds=0.001
    )
    assert result["harness_error"] is True
    assert result["non_finite"] is False
    assert result["success"] is False
    assert result["failure_reason"] == "harness_error"


def test_extraction_reports_non_finite(env, monkeypatch):
    env.reset(41)
    monkeypatch.setattr(env, "is_finite", lambda: False)
    result = env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.35, 3.0), max_seconds=0.001
    )
    assert result["non_finite"] is True
    assert result["harness_error"] is False
    assert result["success"] is False
    assert result["failure_reason"] == "non_finite"


def test_extraction_reports_stuck_timeout(env):
    env.reset(41)
    result = env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.0, 1.0e-12), max_seconds=0.001
    )
    assert result["timeout"] is True
    assert result["stuck"] is True
    assert result["success"] is False
    assert result["failure_reason"] == "stuck"


def test_extraction_reports_target_lost(env, monkeypatch):
    env.reset(41)
    monkeypatch.setattr(env, "_target_lost", lambda *args: True)
    result = env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.35, 3.0), max_seconds=0.001
    )
    assert result["target_lost"] is True
    assert result["success"] is False
    assert result["failure_reason"] == "target_lost"


def test_lift_uses_public_nominal_mass_not_sampled_mass(env, monkeypatch):
    env.reset(41)
    monkeypatch.setitem(env._public_prior, "nominal_mass_kg", 0.040)
    env._env.model.body_mass[np.asarray(env._env.body_ids)] *= 3.0
    applied = []

    def record_wrench(block_id, force, torque_xyz=None):
        applied.append(np.asarray(force, dtype=float).copy())

    monkeypatch.setattr(env._env, "apply_extraction_wrench", record_wrench)
    env.execute_extraction(
        ExtractAction(53, 1, 0.03, 0.35, 10.0), max_seconds=0.001
    )
    assert applied
    assert applied[0][2] == pytest.approx(0.35 * 0.040 * 9.81)
