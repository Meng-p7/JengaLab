from __future__ import annotations

from types import SimpleNamespace

import mujoco
import numpy as np

from jengalab.phase4.contact_observables import cone_observables, forward_synchronize
from scripts.phase4_friction_cone import build_model


def test_pyramidal_and_elliptic_cones_use_different_scalars():
    tangent = np.array([0.3, 0.2])
    pyramidal_model = SimpleNamespace(opt=SimpleNamespace(cone=int(mujoco.mjtCone.mjCONE_PYRAMIDAL)))
    elliptic_model = SimpleNamespace(opt=SimpleNamespace(cone=int(mujoco.mjtCone.mjCONE_ELLIPTIC)))
    contact = SimpleNamespace(dim=3)
    pyramidal = cone_observables(pyramidal_model, contact, tangent, 1.0)
    elliptic = cone_observables(elliptic_model, contact, tangent, 1.0)
    assert np.isclose(pyramidal.tangent_l1_ratio, 0.5)
    assert np.isclose(pyramidal.cone_ratio, 0.5)
    assert np.isclose(elliptic.tangent_norm_ratio, np.sqrt(0.13))
    assert np.isclose(elliptic.cone_ratio, np.sqrt(0.13))


def test_forward_synchronize_updates_contact_geometry_at_current_qpos():
    model, data = build_model("pyramidal")
    for _ in range(200):
        mujoco.mj_step(model, data)
    before = data.contact[0].pos.copy()
    joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "top_joint")
    address = model.jnt_qposadr[joint]
    data.qpos[address] += 0.002
    stale = data.contact[0].pos.copy()
    assert np.array_equal(stale, before)
    forward_synchronize(model, data)
    assert not np.allclose(data.contact[0].pos, before, atol=1e-12)
