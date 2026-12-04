"""Fresh heterogeneous-Jenga validation of friction mixing observability."""

from __future__ import annotations

import argparse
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

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ProbeAction


MIX_ENUM = {"max": 0, "geometric": 1, "min": 2}


def mixed_friction(rule: str, mu_a: float, mu_b: float) -> float:
    if rule == "max":
        return max(mu_a, mu_b)
    if rule == "min":
        return min(mu_a, mu_b)
    return math.sqrt(mu_a * mu_b)


def run_one(payload):
    rule, seed = payload
    env = Phase2Environment(
        {
            "physics": {"timestep_s": 0.002, "contact": {"friction": 0.5}},
            "randomization": {"friction_std": 0.15, "friction_min": 0.05, "friction_max": 1.2},
            "initial_state": {"position_perturbation_m": 0.001, "rotation_perturbation_rad": 0.001 / 0.075},
        }
    )
    env.reset(seed)
    env._env.model.opt.fricmix = MIX_ENUM[rule]
    true = {
        bid: float(env._env.model.geom_friction[env._env.blocks[bid].geom_id, 0])
        for bid in env.block_ids
    }
    table_mu = float(env._env.model.geom_friction[0, 0])
    target_id = 51
    axis = env._directed_axis(target_id, 1)
    initial = env._positions()
    initial_target = initial[target_id].copy()
    initial_height = float(np.max(np.delete(initial[:, 2], target_id)))
    steps = int(math.ceil(0.45 / env._env.model.opt.timestep))
    best = None
    for index in range(steps):
        force = 0.22 * (index + 1) / steps
        env._env.clear_wrenches()
        env._env.apply_extraction_wrench(target_id, axis * force)
        env._env.step(1)
        contacts = []
        for contact in env.observe().contacts:
            if target_id not in (contact.block_a, contact.block_b) or contact.normal_force <= 1e-12:
                continue
            other = contact.block_b if contact.block_a == target_id else contact.block_a
            other_mu = table_mu if other == -1 else true[other]
            expected = mixed_friction(rule, true[target_id], other_mu)
            contacts.append(
                {
                    "other_block": other,
                    "observed_ratio": contact.tangent_force / contact.normal_force,
                    "expected_mixed_friction": expected,
                    "other_true_friction": other_mu,
                }
            )
        if contacts:
            aggregate = max(item["observed_ratio"] for item in contacts)
            if best is None or aggregate > best["aggregate_ratio"]:
                best = {"aggregate_ratio": aggregate, "contacts": contacts}
        target = env._env.data.xpos[env._env.blocks[target_id].body_id]
        displacement = float(np.dot(target - initial_target, axis))
        measure = env._measure(initial, target_id, initial_height)
        if displacement > 0.010 or measure["non_target_max_displacement"] > 0.015 or env._structural_collapse(measure):
            break
    env._env.clear_wrenches()
    env._env.settle(0.2)
    if best is None:
        best = {"aggregate_ratio": None, "contacts": []}
    return {
        "mixing_rule": rule,
        "seed": seed,
        "target_block": target_id,
        "true_target_friction": true[target_id],
        "table_friction": table_mu,
        "aggregate_ratio": best["aggregate_ratio"],
        "contacts": best["contacts"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-seed", type=int, default=35001)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "phase3_jenga_mixing.jsonl")
    args = parser.parse_args()
    tasks = [(rule, seed) for rule in MIX_ENUM for seed in range(args.start_seed, args.start_seed + args.count)]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    output = args.output
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
