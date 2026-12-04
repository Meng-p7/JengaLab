from __future__ import annotations

import numpy as np

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ProbeAction
from jengalab.phase4.saturated_probe import probe_saturated_contacts


def test_saturated_probe_records_only_developed_sliding_contacts():
    env = Phase2Environment(
        {
            "physics": {"contact": {"friction": 0.5}},
            "randomization": {"friction_std": 0.15, "friction_min": 0.05, "friction_max": 1.2},
        }
    )
    env.reset(41)
    result = probe_saturated_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
    assert result.contacts
    assert result.target_limit_reached
    assert not result.non_target_safety_violation
    assert not result.structural_collapse
    assert all(contact.slip_speed >= 1e-5 for contact in result.contacts)
    true = {
        block_id: float(env._env.model.geom_friction[env._env.blocks[block_id].geom_id, 0])
        for block_id in env.block_ids
    }
    table_mu = float(env._env.model.geom_friction[0, 0])
    for contact in result.contacts:
        other_mu = table_mu if contact.other_block == -1 else true[contact.other_block]
        expected = max(true[result.block_id], other_mu)
        assert contact.cone_type == "pyramidal"
        assert contact.condim == 3
        assert np.isclose(contact.observed_ratio, expected, atol=1e-6)
        assert np.isclose(contact.tangent_l1_ratio, contact.observed_ratio, atol=1e-12)


def test_saturated_probe_has_no_hidden_material_fields():
    env = Phase2Environment()
    env.reset(41)
    result = probe_saturated_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
    assert "friction" not in result.__dict__
    assert "mass" not in result.__dict__
    assert "model" not in result.__dict__
    assert "data" not in result.__dict__
