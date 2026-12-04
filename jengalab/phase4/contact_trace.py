"""Full contact-force and slip-velocity traces for friction probe analysis."""

from __future__ import annotations

import math
from dataclasses import dataclass

import mujoco
import numpy as np

from jengalab.phase2.actions import ProbeAction
from jengalab.phase4.contact_observables import cone_observables, forward_synchronize


@dataclass(frozen=True)
class ContactTracePoint:
    time_s: float
    other_block: int
    ratio: float
    tangent_l1_ratio: float
    tangent_norm_ratio: float
    tangent_max_component_ratio: float
    cone_ratio: float
    cone_type: str
    condim: int
    contact_id: int
    contact_pos: tuple[float, float, float]
    contact_frame: tuple[tuple[float, float, float], ...]
    effective_friction: float
    slip_speed: float
    normal_force: float
    tangent_1: float
    tangent_2: float


@dataclass(frozen=True)
class ProbeTrace:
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
    traces: tuple[ContactTracePoint, ...]


def _body_velocity_at(env, body_id: int, point: np.ndarray) -> np.ndarray:
    velocity = np.zeros(6)
    mujoco.mj_objectVelocity(
        env._env.model,
        env._env.data,
        mujoco.mjtObj.mjOBJ_BODY,
        body_id,
        velocity,
        0,
    )
    return velocity[3:6] + np.cross(velocity[:3], point - env._env.data.xpos[body_id])


def probe_with_traces(
    env,
    action: ProbeAction,
    max_target_displacement: float = 0.010,
    max_non_target_displacement: float = 0.015,
) -> ProbeTrace:
    if not isinstance(action, ProbeAction):
        raise TypeError("action must be a ProbeAction")
    target_id = env._validate_block_id(action.block_id)
    direction = env._validate_direction(action.direction)
    if action.peak_force <= 0 or action.duration <= 0:
        raise ValueError("probe force and duration must be positive")
    axis = env._directed_axis(target_id, direction)
    initial = env._positions()
    initial_target = initial[target_id].copy()
    initial_height = float(np.max(np.delete(initial[:, 2], target_id)))
    timestep = float(env._env.model.opt.timestep)
    steps = int(math.ceil(action.duration / timestep))
    force_at_1mm_target_displacement = None
    max_target = 0.0
    max_other = 0.0
    target_limit = False
    non_target_violation = False
    structural = False
    traces: list[ContactTracePoint] = []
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
        target_position = env._env.data.xpos[env._env.blocks[target_id].body_id]
        displacement = float(np.dot(target_position - initial_target, axis))
        max_target = max(max_target, displacement)
        if force_at_1mm_target_displacement is None and displacement >= 0.001:
            force_at_1mm_target_displacement = float(force)

        for contact_index in range(int(env._env.data.ncon)):
            contact = env._env.data.contact[contact_index]
            body_a = int(env._env.model.geom_bodyid[int(contact.geom1)])
            body_b = int(env._env.model.geom_bodyid[int(contact.geom2)])
            block_a = env._env.body_id_to_block.get(body_a, -1)
            block_b = env._env.body_id_to_block.get(body_b, -1)
            if target_id not in (block_a, block_b):
                continue
            other = block_b if block_a == target_id else block_a
            point = np.asarray(contact.pos, dtype=float)
            relative_velocity = _body_velocity_at(env, body_a, point) - _body_velocity_at(env, body_b, point)
            frame = np.asarray(contact.frame, dtype=float).reshape(3, 3)
            slip_speed = float(np.linalg.norm(frame[1:] @ relative_velocity))
            mujoco.mj_contactForce(env._env.model, env._env.data, contact_index, contact_force)
            normal = max(0.0, float(contact_force[0]))
            tangent = contact_force[1:3].copy()
            if normal <= 1e-10:
                continue
            ratio = float(tangent[0] / normal)
            observables = cone_observables(env._env.model, contact, tangent, normal)
            traces.append(
                ContactTracePoint(
                    time_s=float(env._env.data.time),
                    other_block=int(other),
                    ratio=ratio,
                    tangent_l1_ratio=observables.tangent_l1_ratio,
                    tangent_norm_ratio=observables.tangent_norm_ratio,
                    tangent_max_component_ratio=observables.tangent_max_component_ratio,
                    cone_ratio=observables.cone_ratio,
                    cone_type=observables.cone_type,
                    condim=observables.condim,
                    contact_id=int(contact_index),
                    contact_pos=tuple(float(value) for value in contact.pos),
                    contact_frame=tuple(
                        tuple(float(value) for value in row)
                        for row in np.asarray(contact.frame, dtype=float).reshape(3, 3)
                    ),
                    effective_friction=float(contact.mu),
                    slip_speed=slip_speed,
                    normal_force=normal,
                    tangent_1=float(tangent[0]),
                    tangent_2=float(tangent[1]),
                )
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
    return ProbeTrace(
        block_id=target_id,
        direction=direction,
        peak_force=float(action.peak_force),
        duration=float((index + 1) * timestep) if steps else 0.0,
        force_at_1mm_target_displacement=force_at_1mm_target_displacement,
        max_target_displacement=float(max_target),
        max_non_target_displacement=float(max_other),
        target_limit_reached=bool(target_limit),
        non_target_safety_violation=bool(non_target_violation),
        structural_collapse=bool(structural),
        traces=tuple(traces),
    )
