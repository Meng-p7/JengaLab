"""Phase-2 feasibility check: can a low-risk force ramp identify hidden friction?"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.simulation import JengaEnvironment, load_config


def run_probe(friction: float, seed: int, block_id: int = 51) -> dict:
    env = JengaEnvironment(
        load_config(
            {
                "physics": {
                    "timestep_s": 0.002,
                    "solver_iterations": 100,
                    "contact": {"friction": friction},
                },
                "initial_state": {
                    "position_perturbation_m": 0.001,
                    "rotation_perturbation_rad": 0.001 / 0.075,
                },
            }
        )
    )
    env.reset(seed=seed)
    env.settle(0.5)
    initial = {i: env.get_block_state(i)["position"].copy() for i in env.block_ids}
    target_initial = initial[block_id].copy()
    state = env.get_block_state(block_id)
    from scipy.spatial.transform import Rotation

    quat = state["quaternion"]
    axis = Rotation.from_quat(quat[[1, 2, 3, 0]]).as_matrix()[:, 0]
    axis[2] = 0.0
    axis /= np.linalg.norm(axis)

    peak_force = 0.25
    duration = 0.5
    steps = int(duration / env.model.opt.timestep)
    slip_force = None
    max_target_disp = 0.0
    max_other_disp = 0.0
    collapse = False
    for index in range(steps):
        force = peak_force * (index + 1) / steps
        env.clear_wrenches()
        env.apply_extraction_wrench(block_id, axis * force)
        env.step(1)
        target = env.get_block_state(block_id)["position"]
        target_disp = float(np.dot(target - target_initial, axis))
        max_target_disp = max(max_target_disp, target_disp)
        if slip_force is None and target_disp >= 0.001:
            slip_force = float(force)
        other = []
        for other_id in env.block_ids:
            if other_id == block_id:
                continue
            pos = env.get_block_state(other_id)["position"]
            other.append(float(np.linalg.norm(pos - initial[other_id])))
        max_other_disp = max(max_other_disp, max(other, default=0.0))
        if max_other_disp > 0.025 or not env.is_finite():
            collapse = True
            break

    env.clear_wrenches()
    env.settle(0.3)
    final_other = []
    for other_id in env.block_ids:
        if other_id == block_id:
            continue
        pos = env.get_block_state(other_id)["position"]
        final_other.append(float(np.linalg.norm(pos - initial[other_id])))
    max_other_disp = max(max_other_disp, max(final_other, default=0.0))
    return {
        "friction": friction,
        "seed": seed,
        "block_id": block_id,
        "peak_force_n": peak_force,
        "duration_s": duration,
        "slip_force_n": slip_force,
        "max_target_displacement_m": max_target_disp,
        "max_non_target_displacement_m": max_other_disp,
        "collapse": collapse or max_other_disp > 0.025,
        "finite": env.is_finite(),
    }


def main() -> int:
    rows = []
    for friction in (0.30, 0.50, 0.70):
        for seed in (31001, 31002, 31003):
            row = run_probe(friction, seed)
            rows.append(row)
            print(json.dumps(row), flush=True)
    output = Path("results/phase2_microprobe_feasibility.jsonl")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
