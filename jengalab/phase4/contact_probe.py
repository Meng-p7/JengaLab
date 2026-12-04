"""Cone-aware contact-resolved probes for Phase-4 decision experiments."""

from __future__ import annotations

import math
from dataclasses import dataclass

import mujoco
import numpy as np

from jengalab.phase2.actions import ProbeAction
from jengalab.phase4.contact_observables import cone_observables, forward_synchronize


@dataclass(frozen=True)
class ContactRatioObservation:
    other_block: int
    observed_ratio: float
    tangent_l1_ratio: float
    tangent_norm_ratio: float
    tangent_max_component_ratio: float
    cone_type: str
    condim: int
    contact_id: int
    effective_friction: float
    normal_force: float
    tangent_force: float


@dataclass(frozen=True)
class ContactProbeResult:
    block_id: int
    direction: int
    peak_force: float
    duration: float
    force_at_1mm_target_displacement: float | None
    max_target_displacement: float
    max_non_target_displacement: float
    target_limit_reached: bool
    non_target_safety_violation: bool
    structural_collapse: bool
    contacts: tuple[ContactRatioObservation, ...]


def probe_with_contacts(
    env,
    action: ProbeAction,
    max_target_displacement: float = 0.010,
    max_non_target_displacement: float = 0.015,
) -> ContactProbeResult:
    if not isinstance(action, ProbeAction):
        raise TypeError("action must be a ProbeAction")
    target_id = env._validate_block_id(action.block_id)
    direction = env._validate_direction(action.direction)
    if not math.isfinite(action.peak_force) or action.peak_force <= 0:
        raise ValueError("peak_force must be finite and positive")
    if not math.isfinite(action.duration) or action.duration <= 0:
        raise ValueError("duration must be finite and positive")
    if max_target_displacement <= 0 or max_non_target_displacement <= 0:
        raise ValueError("probe limits must be positive")

    axis = env._directed_axis(target_id, direction)
    initial = env._positions()
    initial_target = initial[target_id].copy()
    initial_height = float(np.max(np.delete(initial[:, 2], target_id)))
    timestep = float(env._env.model.opt.timestep)
    steps = int(math.ceil(action.duration / timestep))
    force_at_1mm = None
    max_target = 0.0
    max_other = 0.0
    target_limit = False
    non_target_violation = False
    structural = False
    per_contact: dict[int, ContactRatioObservation] = {}
    contact_force = np.zeros(6)

    for index in range(steps):
        force = float(action.peak_force) * (index + 1) / steps
        env._env.clear_wrenches()
        env._env.apply_extraction_wrench(target_id, axis * force)
        env._env.step(1)
        forward_synchronize(env._env.model, env._env.data)
        if not env.is_finite():
            structural = True
            break
        measure = env._measure(initial, target_id, initial_height)
        max_other = max(max_other, measure["non_target_max_displacement"])
        target = env._env.data.xpos[env._env.blocks[target_id].body_id]
        displacement = float(np.dot(target - initial_target, axis))
        max_target = max(max_target, displacement)
        if force_at_1mm is None and displacement >= 0.001:
            force_at_1mm = float(force)
        for contact_index in range(int(env._env.data.ncon)):
            contact = env._env.data.contact[contact_index]
            body_a = int(env._env.model.geom_bodyid[int(contact.geom1)])
            body_b = int(env._env.model.geom_bodyid[int(contact.geom2)])
            block_a = env._env.body_id_to_block.get(body_a, -1)
            block_b = env._env.body_id_to_block.get(body_b, -1)
            if target_id not in (block_a, block_b):
                continue
            mujoco.mj_contactForce(env._env.model, env._env.data, contact_index, contact_force)
            normal = max(0.0, float(contact_force[0]))
            if normal <= 1e-12:
                continue
            other = block_b if block_a == target_id else block_a
            tangent = contact_force[1:3].copy()
            observables = cone_observables(env._env.model, contact, tangent, normal)
            previous = per_contact.get(other)
            if previous is None or observables.cone_ratio > previous.observed_ratio:
                per_contact[other] = ContactRatioObservation(
                    other_block=int(other),
                    observed_ratio=observables.cone_ratio,
                    tangent_l1_ratio=observables.tangent_l1_ratio,
                    tangent_norm_ratio=observables.tangent_norm_ratio,
                    tangent_max_component_ratio=observables.tangent_max_component_ratio,
                    cone_type=observables.cone_type,
                    condim=observables.condim,
                    contact_id=int(contact_index),
                    effective_friction=float(contact.mu),
                    normal_force=normal,
                    tangent_force=float(np.linalg.norm(tangent)),
                )
        target_limit = target_limit or displacement > max_target_displacement
        non_target_violation = non_target_violation or measure["non_target_max_displacement"] > max_non_target_displacement
        structural = structural or env._structural_collapse(measure)
        if target_limit or non_target_violation or structural:
            break

    env._env.clear_wrenches()
    env._env.settle(0.2)
    if env.is_finite():
        measure = env._measure(initial, target_id, initial_height)
        max_other = max(max_other, measure["non_target_max_displacement"])
        non_target_violation = non_target_violation or max_other > max_non_target_displacement
        structural = structural or env._structural_collapse(measure)
    else:
        structural = True
    return ContactProbeResult(
        block_id=target_id,
        direction=direction,
        peak_force=float(action.peak_force),
        duration=float((index + 1) * timestep) if steps else 0.0,
        force_at_1mm_target_displacement=force_at_1mm,
        max_target_displacement=float(max_target),
        max_non_target_displacement=float(max_other),
        target_limit_reached=bool(target_limit),
        non_target_safety_violation=bool(non_target_violation),
        structural_collapse=bool(structural),
        contacts=tuple(per_contact[key] for key in sorted(per_contact)),
    )
