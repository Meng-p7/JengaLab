"""Measure pyramidal and elliptic friction-cone observables under rotated sliding."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase4.contact_observables import cone_observables, forward_synchronize


def build_model(cone: str):
    xml = f"""
    <mujoco model="friction_cone">
      <option timestep="0.001" solver="Newton" iterations="100" integrator="implicitfast" cone="{cone}"/>
      <worldbody>
        <geom name="table" type="plane" size="1 1 0.1" friction="0.5 0.005 0.0001"/>
        <body name="bottom" pos="0 0 0.02">
          <geom name="bottom_geom" type="box" size="0.05 0.025 0.02" mass="0.02" friction="0.5 0.005 0.0001"/>
        </body>
        <body name="top" pos="0 0 0.06">
          <freejoint name="top_joint"/>
          <geom name="top_geom" type="box" size="0.05 0.025 0.02" mass="0.02" friction="0.5 0.005 0.0001"/>
        </body>
      </worldbody>
    </mujoco>
    """
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def _body_velocity_at(model, data, body_id: int, point: np.ndarray) -> np.ndarray:
    velocity = np.zeros(6)
    mujoco.mj_objectVelocity(model, data, mujoco.mjtObj.mjOBJ_BODY, body_id, velocity, 0)
    return velocity[3:6] + np.cross(velocity[:3], point - data.xpos[body_id])


def run_one(cone: str, angle_deg: float, seed: int) -> dict:
    model, data = build_model(cone)
    rng = np.random.default_rng(seed)
    top_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "top")
    bottom_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "bottom")
    joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "top_joint")
    address = model.jnt_qposadr[joint]
    data.qpos[address] += float(rng.uniform(-1e-4, 1e-4))
    data.qpos[address + 1] += float(rng.uniform(-1e-4, 1e-4))
    for _ in range(200):
        mujoco.mj_step(model, data)
        forward_synchronize(model, data)
    initial = data.qpos[address : address + 2].copy()
    angle = math.radians(angle_deg)
    direction = np.array([math.cos(angle), math.sin(angle), 0.0])
    peak_force = 0.25
    steps = 800
    incipient = None
    sustained = None
    sustained_steps = 0
    contact_force = np.zeros(6)
    for index in range(steps):
        force = peak_force * (index + 1) / steps
        data.xfrc_applied[:] = 0.0
        data.xfrc_applied[top_body, :3] = direction * force
        mujoco.mj_step(model, data)
        forward_synchronize(model, data)
        displacement = float(np.linalg.norm(data.qpos[address : address + 2] - initial))
        if displacement < 0.001:
            continue
        for contact_index in range(data.ncon):
            contact = data.contact[contact_index]
            if {int(contact.geom1), int(contact.geom2)} != {1, 2}:
                continue
            mujoco.mj_contactForce(model, data, contact_index, contact_force)
            normal = abs(float(contact_force[0]))
            tangent = contact_force[1:3].copy()
            if normal <= 1e-12:
                continue
            frame = np.asarray(contact.frame, dtype=float).reshape(3, 3)
            point = np.asarray(contact.pos, dtype=float)
            relative_velocity = _body_velocity_at(model, data, top_body, point) - _body_velocity_at(
                model, data, bottom_body, point
            )
            slip_speed = float(np.linalg.norm(frame[1:] @ relative_velocity))
            applied_tangent = frame[1:] @ (direction * force)
            observables = cone_observables(model, contact, tangent, normal)
            snapshot = {
                "cone_type": observables.cone_type,
                "condim": observables.condim,
                "contact_id": int(contact_index),
                "contact_pos": [float(value) for value in point],
                "contact_frame": frame.tolist(),
                "effective_friction": float(contact.mu),
                "force_n": force,
                "normal_force_n": normal,
                "tangent_1_n": float(tangent[0]),
                "tangent_2_n": float(tangent[1]),
                "tangent_l1_ratio": observables.tangent_l1_ratio,
                "tangent_norm_ratio": observables.tangent_norm_ratio,
                "tangent_max_component_ratio": observables.tangent_max_component_ratio,
                "cone_ratio": observables.cone_ratio,
                "applied_tangent_1_n": float(applied_tangent[0]),
                "applied_tangent_2_n": float(applied_tangent[1]),
                "applied_angle_in_contact_frame_deg": float(
                    math.degrees(math.atan2(applied_tangent[1], applied_tangent[0]))
                ),
                "slip_speed": slip_speed,
                "displacement_m": displacement,
            }
            if incipient is None:
                incipient = snapshot
            sustained_steps = sustained_steps + 1 if slip_speed >= 1e-4 else 0
            if sustained is None and displacement >= 0.010 and sustained_steps >= 10:
                sustained = snapshot
            break
        if sustained is not None:
            break
    return {
        "cone": cone,
        "angle_deg": angle_deg,
        "seed": seed,
        "at_1mm": incipient,
        "sustained_10mm": sustained,
    }


def main() -> int:
    rows = [
        run_one(cone, angle, seed)
        for cone in ("pyramidal", "elliptic")
        for angle in (0.0, 45.0, 90.0)
        for seed in (51001, 51002, 51003)
    ]
    output = ROOT / "results" / "phase4_friction_cone.jsonl"
    output.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
