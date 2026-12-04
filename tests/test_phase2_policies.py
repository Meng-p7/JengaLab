from __future__ import annotations

from dataclasses import replace

import numpy as np

from jengalab.phase2.actions import ExtractAction, ProbeAction
from jengalab.phase2.observations import (
    BlockObservation,
    Observation,
    ProbeResult,
)
from jengalab.phase2.policies import (
    ActiveProbeStaticPolicy,
    ContactGraphStaticPolicy,
    NoProbeStaticPolicy,
    PHASE2_POLICIES,
    RandomProbeStaticPolicy,
)


def observation() -> Observation:
    blocks = []
    for layer in range(18):
        for slot in range(3):
            offset = (slot - 1) * 0.0252
            position = np.array([0.0, offset, 0.0075 + layer * 0.0151])
            quaternion = np.array([1.0, 0.0, 0.0, 0.0])
            if layer % 2:
                position = np.array([offset, 0.0, 0.0075 + layer * 0.0151])
                quaternion = np.array([np.sqrt(0.5), 0.0, 0.0, np.sqrt(0.5)])
            blocks.append(
                BlockObservation(
                    block_id=layer * 3 + slot,
                    layer=layer,
                    slot=slot,
                    position=position,
                    quaternion=quaternion,
                    linear_velocity=np.zeros(3),
                    angular_velocity=np.zeros(3),
                )
            )
    return Observation(
        time_s=0.5,
        blocks=tuple(blocks),
        contacts=(),
        last_probe=None,
        extracted=(),
        done=False,
        public_prior={
            "nominal_mass_kg": 0.020,
            "friction_range": [0.1, 0.9],
            "timestep_s": 0.002,
            "block_dimensions_m": [0.075, 0.025, 0.015],
        },
    )


def test_observation_serialization_has_no_hidden_material_fields():
    payload = observation().to_dict()
    assert "mass" not in payload
    assert "friction" not in payload
    assert "model" not in payload
    assert "data" not in payload
    assert set(payload["public_prior"]) == {
        "nominal_mass_kg",
        "friction_range",
        "timestep_s",
        "block_dimensions_m",
    }
    assert not observation().blocks[0].position.flags.writeable
    assert not observation().blocks[0].quaternion.flags.writeable


def test_static_and_contact_graph_policies_return_leak_free_actions():
    obs = observation()
    assert isinstance(NoProbeStaticPolicy().act(obs, np.random.default_rng(1)), ExtractAction)
    assert isinstance(ContactGraphStaticPolicy().act(obs, np.random.default_rng(1)), ExtractAction)


def test_random_probe_policy_uses_probe_budget_then_extracts():
    policy = RandomProbeStaticPolicy(max_probes=1)
    obs = observation()
    policy.reset(obs)
    assert isinstance(policy.act(obs, np.random.default_rng(1)), ProbeAction)
    assert isinstance(policy.act(obs, np.random.default_rng(1)), ExtractAction)


def test_active_policy_updates_posterior_from_observable_probe():
    policy = ActiveProbeStaticPolicy(max_probes=1)
    obs = observation()
    policy.reset(obs)
    first = policy.act(obs, np.random.default_rng(2))
    assert isinstance(first, ProbeAction)
    assert policy.posterior is not None
    before = policy.posterior.mean(first.block_id)
    probe = ProbeResult(
        block_id=first.block_id,
        direction=first.direction,
        peak_force=first.peak_force,
        duration=first.duration,
        slip_force=0.08,
        max_target_displacement=0.075,
        max_friction_ratio=0.68,
        aborted=False,
        collapse=False,
    )
    obs = replace(obs, last_probe=probe)
    second = policy.act(obs, np.random.default_rng(2))
    assert isinstance(second, ExtractAction)
    after = policy.posterior.mean(first.block_id)
    assert after > before
    assert policy.report()["mean"] > 0.5


def test_policy_registry_contains_expected_methods():
    assert {
        "no_probe_static",
        "contact_graph_static",
        "random_probe_static",
        "grid_probe_static",
        "active_probe_static",
        "active_probe_control",
        "active_probe_no_risk",
        "active_probe_risk_aware",
        "oracle_friction",
        "oracle_risk_aware",
    } == set(PHASE2_POLICIES)
