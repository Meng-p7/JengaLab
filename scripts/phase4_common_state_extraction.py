"""Paired extraction from one canonical settled state across friction-mixing rules."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ExtractAction


MIX_ENUM = {"max": 0, "geometric": 1, "min": 2}


def state_hash(qpos: np.ndarray, qvel: np.ndarray) -> str:
    return hashlib.sha256(qpos.tobytes() + qvel.tobytes()).hexdigest()


def run_one(seed: int) -> list[dict]:
    env = Phase2Environment(
        {
            "physics": {"timestep_s": 0.002, "contact": {"friction": 0.5}},
            "randomization": {"friction_std": 0.15, "friction_min": 0.05, "friction_max": 1.2},
            "initial_state": {"position_perturbation_m": 0.001, "rotation_perturbation_rad": 0.001 / 0.075},
        }
    )
    env._env.model.opt.fricmix = MIX_ENUM["max"]
    env.reset(seed)
    canonical_qpos = env._env.data.qpos.copy()
    canonical_qvel = env._env.data.qvel.copy()
    canonical_hash = state_hash(canonical_qpos, canonical_qvel)
    rows = []
    for rule, enum_value in MIX_ENUM.items():
        env._env.model.opt.fricmix = enum_value
        env._env.data.qpos[:] = canonical_qpos
        env._env.data.qvel[:] = canonical_qvel
        env._env.data.time = 0.0
        env._env.clear_wrenches()
        mujoco.mj_forward(env._env.model, env._env.data)
        restored_hash = state_hash(env._env.data.qpos, env._env.data.qvel)
        result = env.execute_extraction(
            ExtractAction(51, 1, 0.02, 0.35, 3.0),
            max_seconds=8.0,
            safety_displacement=0.015,
        )
        rows.append(
            {
                "seed": seed,
                "rule": rule,
                "canonical_state_sha256": canonical_hash,
                "restored_state_sha256": restored_hash,
                "state_identical": restored_hash == canonical_hash,
                "action": {"block_id": 51, "direction": 1, "target_speed": 0.02, "lift_fraction": 0.35, "max_force": 3.0},
                **result,
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-seed", type=int, default=46001)
    parser.add_argument("--count", type=int, default=24)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "phase4_common_state_extraction.jsonl")
    args = parser.parse_args()
    seeds = list(range(args.start_seed, args.start_seed + args.count))
    with ProcessPoolExecutor(max_workers=4) as executor:
        nested = list(executor.map(run_one, seeds))
    rows = [row for group in nested for row in group]
    output = args.output
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
