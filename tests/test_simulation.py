"""Focused rigid-body regression tests for the 54-block Jenga environment."""

import numpy as np
import mujoco
import pytest

from jengalab import JengaEnvironment, load_config


@pytest.fixture
def env():
    return JengaEnvironment()


def test_structure_ids_layers_and_alternating_orientation(env):
    assert env.block_ids == tuple(range(54))
    assert len(env.body_ids) == len(set(env.body_ids)) == 54
    assert len(env.geom_ids) == len(set(env.geom_ids)) == 54
    assert env.model.nq == 54 * 7
    assert env.model.nv == 54 * 6
    assert np.count_nonzero(env.model.jnt_type == mujoco.mjtJoint.mjJNT_FREE) == 54
    assert len(env.layers) == 18
    assert tuple(layer.block_ids for layer in env.layers) == tuple(
        tuple(range(3 * layer, 3 * layer + 3)) for layer in range(18)
    )
    for layer_index, layer in enumerate(env.layers):
        assert layer.long_axis == ("x" if layer_index % 2 == 0 else "y")
        for block_id in layer.block_ids:
            metadata = env.blocks[block_id]
            state = env.get_block_state(block_id)
            assert metadata.layer == layer_index
            assert state["body_id"] == metadata.body_id
            assert state["geom_id"] == metadata.geom_id
            local_x_world = env.data.xmat[metadata.body_id].reshape(3, 3)[:, 0]
            expected = np.array([1.0, 0.0, 0.0]) if layer_index % 2 == 0 else np.array([0.0, 1.0, 0.0])
            np.testing.assert_allclose(local_x_world, expected, atol=1.0e-12)


def test_static_stack_settles_without_collapse(env):
    metrics = env.settle(2.2)
    assert metrics["time_s"] == pytest.approx(2.2, abs=1.0e-9)
    assert metrics["finite"] is True
    assert env.is_finite()
    assert metrics["fallen_count"] == 0
    assert metrics["max_tilt_deg"] < 0.1
    assert metrics["com_inside_support"] is True
    assert metrics["support_area_m2"] > 0.005
    assert metrics["active_contacts"] > 50
    assert 0.26 < metrics["tower_height_m"] < 0.28
    collapse = env.get_collapse_metrics()
    assert collapse["collapse_proxy"] is False
    assert collapse["max_vertical_drop_m"] < 0.006


def test_extraction_wrench_is_persistent_and_physically_moves_block(env):
    env.settle(0.2)
    block_id = 53
    before = env.get_block_state(block_id)
    env.apply_extraction_wrench(block_id, [0.0, 0.20, 0.0])
    immediate = env.get_block_state(block_id)
    np.testing.assert_array_equal(immediate["position"], before["position"])
    np.testing.assert_allclose(immediate["applied_force"], [0.0, 0.20, 0.0])
    metrics = env.settle(0.25)
    after = env.get_block_state(block_id)
    displacement = np.linalg.norm(after["position"] - before["position"])
    assert displacement > 0.02
    assert np.linalg.norm(after["linear_velocity"]) > 0.01
    assert metrics["finite"]
    env.clear_wrenches()
    cleared = env.get_block_state(block_id)
    np.testing.assert_array_equal(cleared["applied_force"], np.zeros(3))
    np.testing.assert_array_equal(cleared["applied_torque"], np.zeros(3))


def test_contact_and_sliding_friction_are_active():
    config = load_config()
    low = JengaEnvironment(config)
    high = JengaEnvironment(config)
    frictionless_mapping = config.to_dict()
    frictionless_mapping["physics"]["contact"].update(
        {"friction": 0.0, "torsion_friction": 0.0, "rolling_friction": 0.0}
    )
    frictionless = JengaEnvironment(frictionless_mapping)

    def slide(environment, force):
        environment.reset(7)
        environment.settle(0.3)
        before = environment.get_block_state(53)["position"].copy()
        assert environment.active_contacts > 0
        environment.apply_extraction_wrench(53, [0.0, force, 0.0])
        environment.settle(0.25)
        after = environment.get_block_state(53)["position"].copy()
        return float(np.linalg.norm(after - before))

    low_displacement = slide(low, 0.08)
    high_displacement = slide(high, 0.25)
    frictionless_displacement = slide(frictionless, 0.25)
    assert low_displacement < 0.01
    assert high_displacement > 0.05
    assert high_displacement > 5.0 * low_displacement
    assert high_displacement < 0.8 * frictionless_displacement


def test_repeated_reset_and_rollout_are_deterministic(env):
    env.reset(123)
    initial_qpos = env.data.qpos.copy()
    initial_mass = env.model.body_mass.copy()
    initial_friction = env.model.geom_friction.copy()
    env.settle(0.1)
    rollout_qpos = env.data.qpos.copy()

    env.reset(123)
    np.testing.assert_array_equal(env.data.qpos, initial_qpos)
    np.testing.assert_array_equal(env.model.body_mass, initial_mass)
    np.testing.assert_array_equal(env.model.geom_friction, initial_friction)
    env.settle(0.1)
    np.testing.assert_array_equal(env.data.qpos, rollout_qpos)


def test_seeded_perturbation_and_material_randomization_do_not_rebuild():
    config = {
        "initial_state": {"position_perturbation_m": 1.0e-5, "rotation_perturbation_rad": 1.0e-4},
        "randomization": {"mass_relative_std": 0.05, "friction_std": 0.03},
    }
    env = JengaEnvironment(config)
    model_identity = id(env.model)
    canonical = env._initial_qpos.copy()
    env.reset(5)
    qpos = env.data.qpos.copy()
    masses = env.model.body_mass.copy()
    frictions = env.model.geom_friction.copy()
    assert not np.array_equal(qpos, canonical)
    assert np.std(masses[np.asarray(env.body_ids)]) > 0
    assert np.std(frictions[np.asarray(env.geom_ids), 0]) > 0

    env.reset(5)
    assert id(env.model) == model_identity
    np.testing.assert_array_equal(env.data.qpos, qpos)
    np.testing.assert_array_equal(env.model.body_mass, masses)
    np.testing.assert_array_equal(env.model.geom_friction, frictions)
    env.reset(6)
    assert not np.array_equal(env.data.qpos, qpos)
    assert not np.array_equal(env.model.body_mass, masses)


def test_physics_configuration_is_applied_to_mjcf():
    env = JengaEnvironment(
        {
            "physics": {
                "timestep_s": 0.002,
                "solver": "CG",
                "gravity_mps2": [0.0, 0.0, -5.0],
                "contact": {"friction": 0.7, "solref": [0.03, 1.2]},
            }
        }
    )
    assert env.model.opt.timestep == pytest.approx(0.002)
    assert env.model.opt.solver == mujoco.mjtSolver.mjSOL_CG
    np.testing.assert_allclose(env.model.opt.gravity, [0.0, 0.0, -5.0])
    np.testing.assert_allclose(env.model.geom_friction[np.asarray(env.geom_ids), 0], 0.7)
    expected_solref = np.broadcast_to([0.03, 1.2], (54, 2))
    np.testing.assert_allclose(env.model.geom_solref[np.asarray(env.geom_ids), :2], expected_solref)
