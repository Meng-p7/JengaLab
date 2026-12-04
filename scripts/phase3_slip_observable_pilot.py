"""Phase-3 pilot: compare peak vs incipient-slip friction observables."""

from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ProbeAction
from scripts.phase3_identifiability_pilot import CONDITIONS


def run_one(payload):
    name, mu, timestep, solver, solref, mass, seed = payload
    env = Phase2Environment(
        {
            "physics": {
                "timestep_s": timestep,
                "solver": solver,
                "contact": {"friction": mu, "solref": [solref, 1.0]},
            },
            "blocks": {"mass_kg": mass},
            "initial_state": {
                "position_perturbation_m": 0.001,
                "rotation_perturbation_rad": 0.001 / 0.075,
            },
        }
    )
    env.reset(seed)
    target_id = 51
    axis = env._directed_axis(target_id, 1)
    initial = env._positions()
    initial_target = initial[target_id].copy()
    initial_height = float(np.max(np.delete(initial[:, 2], target_id)))
    steps = int(math.ceil(0.45 / timestep))
    slip_force = None
    ratio_at_slip = None
    post_slip_ratios = []
    peak_ratio = 0.0
    max_target = 0.0
    max_other = 0.0
    for index in range(steps):
        force = 0.22 * (index + 1) / steps
        env._env.clear_wrenches()
        env._env.apply_extraction_wrench(target_id, axis * force)
        env._env.step(1)
        ratio = env._target_friction_ratio(target_id)
        peak_ratio = max(peak_ratio, ratio)
        target = env._env.data.xpos[env._env.blocks[target_id].body_id]
        displacement = float(np.dot(target - initial_target, axis))
        max_target = max(max_target, displacement)
        measure = env._measure(initial, target_id, initial_height)
        max_other = max(max_other, measure["non_target_max_displacement"])
        if slip_force is None and displacement >= 0.001:
            slip_force = force
            ratio_at_slip = ratio
        if slip_force is not None:
            post_slip_ratios.append(ratio)
        if displacement > 0.010 or max_other > 0.015 or env._structural_collapse(measure):
            break
    env._env.clear_wrenches()
    env._env.settle(0.2)
    return {
        "condition": name,
        "true_friction": mu,
        "timestep": timestep,
        "solver": solver,
        "solref_time_constant": solref,
        "true_mass": mass,
        "seed": seed,
        "slip_force_n": slip_force,
        "ratio_at_slip": ratio_at_slip,
        "post_slip_ratio_mean": float(np.mean(post_slip_ratios)) if post_slip_ratios else None,
        "peak_friction_ratio": peak_ratio,
        "max_target_displacement_m": max_target,
        "max_non_target_displacement_m": max_other,
    }


def main() -> int:
    tasks = [(*condition, seed) for condition in CONDITIONS for seed in (33001, 33002, 33003)]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    output = ROOT / "results" / "phase3_slip_observable_pilot.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
