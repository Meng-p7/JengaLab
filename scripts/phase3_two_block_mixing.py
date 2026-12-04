"""Controlled two-block experiment for MuJoCo friction mixing rules."""

from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


MIXING_RULES = ("max", "geometric", "min")
FRICTIONS = (0.20, 0.50, 0.80)


def theoretical_mix(rule: str, mu_a: float, mu_b: float) -> float:
    if rule == "max":
        return max(mu_a, mu_b)
    if rule == "min":
        return min(mu_a, mu_b)
    return math.sqrt(mu_a * mu_b)


def build_model(rule: str, mu_a: float, mu_b: float):
    xml = f"""
    <mujoco model="two_block_friction">
      <option timestep="0.002" solver="Newton" iterations="100" integrator="implicitfast" fricmix="{rule}"/>
      <worldbody>
        <geom name="table" type="plane" size="1 1 0.1" friction="0.5 0.005 0.0001"/>
        <body name="bottom" pos="0 0 0.02">
          <geom name="bottom_geom" type="box" size="0.05 0.025 0.02" mass="0.02"
                friction="{mu_a} 0.005 0.0001" rgba="0.7 0.5 0.3 1"/>
        </body>
        <body name="top" pos="0 0 0.06">
          <freejoint name="top_joint"/>
          <geom name="top_geom" type="box" size="0.05 0.025 0.02" mass="0.02"
                friction="{mu_b} 0.005 0.0001" rgba="0.4 0.6 0.8 1"/>
        </body>
      </worldbody>
    </mujoco>
    """
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def contact_ratio(model, data) -> float:
    force = np.zeros(6)
    ratio = 0.0
    for index in range(data.ncon):
        contact = data.contact[index]
        geoms = {int(contact.geom1), int(contact.geom2)}
        if geoms != {1, 2}:
            continue
        mujoco.mj_contactForce(model, data, index, force)
        normal = abs(float(force[0]))
        tangent = float(np.linalg.norm(force[1:3]))
        if normal > 1e-12:
            ratio = max(ratio, tangent / normal)
    return float(ratio)


def run_one(payload):
    rule, mu_a, mu_b, seed = payload
    model, data = build_model(rule, mu_a, mu_b)
    rng = np.random.default_rng(seed)
    top_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "top")
    top_joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "top_joint")
    address = model.jnt_qposadr[top_joint]
    data.qpos[address] += float(rng.uniform(-0.0001, 0.0001))
    data.qpos[address + 1] += float(rng.uniform(-0.0001, 0.0001))
    data.qvel[:] = 0.0
    mujoco.mj_forward(model, data)
    for _ in range(100):
        mujoco.mj_step(model, data)

    initial_x = float(data.qpos[address])
    peak_force = 0.25
    duration = 0.80
    steps = int(duration / model.opt.timestep)
    slip_force = None
    ratio_at_slip = None
    peak_ratio = 0.0
    max_displacement = 0.0
    for index in range(steps):
        force = peak_force * (index + 1) / steps
        data.xfrc_applied[:] = 0.0
        data.xfrc_applied[top_body, 0] = force
        mujoco.mj_step(model, data)
        displacement = float(data.qpos[address] - initial_x)
        max_displacement = max(max_displacement, displacement)
        ratio = contact_ratio(model, data)
        peak_ratio = max(peak_ratio, ratio)
        if slip_force is None and displacement >= 0.001:
            slip_force = float(force)
            ratio_at_slip = float(ratio)
        if displacement > 0.010:
            break
    return {
        "mixing_rule": rule,
        "mu_bottom": mu_a,
        "mu_top": mu_b,
        "seed": seed,
        "theoretical_mixed_friction": theoretical_mix(rule, mu_a, mu_b),
        "slip_force_n": slip_force,
        "ratio_at_slip": ratio_at_slip,
        "peak_friction_ratio": peak_ratio,
        "max_displacement_m": max_displacement,
        "finite": bool(np.isfinite(data.qpos).all() and np.isfinite(data.qvel).all()),
    }


def main() -> int:
    tasks = [
        (rule, mu_a, mu_b, seed)
        for rule in MIXING_RULES
        for mu_a in FRICTIONS
        for mu_b in FRICTIONS
        for seed in (34001, 34002, 34003)
    ]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    output = ROOT / "results" / "phase3_two_block_mixing.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
