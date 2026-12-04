from __future__ import annotations

import numpy as np

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ProbeAction
from jengalab.phase4.contact_probe import probe_with_contacts


def test_probe_returns_contact_resolved_observations():
    env = Phase2Environment()
    env.reset(41)
    result = probe_with_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
    assert result.contacts
    assert result.target_limit_reached
    assert not result.non_target_safety_violation
    assert not result.structural_collapse
    assert result.max_target_displacement >= 0.010
    assert result.max_non_target_displacement < 0.015
    assert all(contact.observed_ratio >= 0 for contact in result.contacts)
    assert all(np.isfinite(contact.normal_force) for contact in result.contacts)


def test_probe_result_contains_no_hidden_material_fields():
    env = Phase2Environment()
    env.reset(41)
    result = probe_with_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
    payload = result.__dict__
    assert "friction" not in payload
    assert "mass" not in payload
    assert "model" not in payload
    assert "data" not in payload
