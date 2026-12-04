"""Paired effect of friction mixing rules on no-probe Jenga extraction."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.benchmark import Phase2Scenario, build_phase2_env, run_phase2_episode
from jengalab.phase2.policies import NoProbeStaticPolicy


MIX_ENUM = {"max": 0, "geometric": 1, "min": 2}


def run_one(payload):
    rule, seed = payload
    scenario = Phase2Scenario(
        scenario_id=f"phase3-{rule}-{seed}",
        seed=seed,
        policy_seed=seed + 100000,
        split="dev",
        tier="mid",
        friction_mean=0.5,
        friction_std=0.15,
        mass_relative_std=0.0,
        perturbation=0.001,
    )
    env = build_phase2_env(scenario)
    env._env.model.opt.fricmix = MIX_ENUM[rule]
    row = run_phase2_episode(
        env,
        scenario,
        NoProbeStaticPolicy(),
        max_actions=2,
        max_extract_seconds=8.0,
        safety_displacement=0.015,
        probe_target_displacement=0.010,
    )
    return {
        "mixing_rule": rule,
        "seed": seed,
        "success": row["success"],
        "safety_violation": row["safety_violation"],
        "structural_collapse": row["structural_collapse"],
        "target_lost": row["target_lost"],
        "stuck": row["stuck"],
        "timeout": row["timeout"],
        "failure_reason": row["failure_reason"],
        "target_clearance": row["target_clearance"],
        "non_target_max_displacement": row["non_target_max_displacement"],
        "wall_time": row["wall_time"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-seed", type=int, default=37001)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "phase3_mixing_extraction_effect.jsonl")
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
