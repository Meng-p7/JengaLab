"""Cone-aware, forward-synchronized contact observables."""

from __future__ import annotations

from dataclasses import dataclass

import mujoco
import numpy as np


@dataclass(frozen=True)
class ConeObservables:
    cone_type: str
    condim: int
    tangent_l1_ratio: float
    tangent_norm_ratio: float
    tangent_max_component_ratio: float
    cone_ratio: float


def forward_synchronize(model, data) -> None:
    """Recompute derived contact fields at the current integrated state."""
    mujoco.mj_forward(model, data)


def cone_observables(model, contact, tangent: np.ndarray, normal: float) -> ConeObservables:
    tangent = np.asarray(tangent, dtype=float)
    if normal <= 0:
        raise ValueError("normal force must be positive")
    l1 = float(np.sum(np.abs(tangent)) / normal)
    norm = float(np.linalg.norm(tangent) / normal)
    max_component = float(np.max(np.abs(tangent)) / normal)
    elliptic = int(model.opt.cone) == int(mujoco.mjtCone.mjCONE_ELLIPTIC)
    return ConeObservables(
        cone_type="elliptic" if elliptic else "pyramidal",
        condim=int(contact.dim),
        tangent_l1_ratio=l1,
        tangent_norm_ratio=norm,
        tangent_max_component_ratio=max_component,
        cone_ratio=norm if elliptic else l1,
    )
