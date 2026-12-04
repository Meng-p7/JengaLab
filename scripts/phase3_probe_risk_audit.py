"""Audit Phase-2 probe risk semantics by replaying frozen formal-test actions."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.benchmark import Phase2Scenario, build_phase2_env


def replay_probe(env, action: dict) -> dict:
    target_id = int(action["block_id"])
    direction = int(action["direction"])
    axis = env._directed_axis(target_id, direction)
    initial = env._positions()
    initial_target = initial[target_id].copy()
    initial_height = float(np.max(np.delete(initial[:, 2], target_id)))
    timestep = float(env._env.model.opt.timestep)
    steps = int(math.ceil(float(action["duration"]) / timestep))
    max_target = 0.0
    max_other = 0.0
    target_limit_hit = False
    non_target_limit_hit = False
    structural = False
    for index in range(steps):
        force = float(action["peak_force"]) * (index + 1) / steps
        env._env.clear_wrenches()
        env._env.apply_extraction_wrench(target_id, axis * force)
        env._env.step(1)
        measure = env._measure(initial, target_id, initial_height)
        target = env._env.data.xpos[env._env.blocks[target_id].body_id]
        displacement = float(np.dot(target - initial_target, axis))
        max_target = max(max_target, displacement)
        max_other = max(max_other, measure["non_target_max_displacement"])
        target_limit_hit = target_limit_hit or displacement > 0.010
        non_target_limit_hit = non_target_limit_hit or measure["non_target_max_displacement"] > 0.015
        structural = structural or env._structural_collapse(measure)
        if target_limit_hit or non_target_limit_hit or structural:
            break
    env._env.clear_wrenches()
    env._env.settle(0.2)
    measure = env._measure(initial, target_id, initial_height)
    max_other = max(max_other, measure["non_target_max_displacement"])
    non_target_limit_hit = non_target_limit_hit or max_other > 0.015
    structural = structural or env._structural_collapse(measure)
    return {
        "block_id": target_id,
        "direction": direction,
        "max_target_displacement_m": max_target,
        "max_non_target_displacement_m": max_other,
        "target_limit_hit": target_limit_hit,
        "non_target_limit_hit": non_target_limit_hit,
        "structural_collapse": structural,
    }


def main() -> int:
    frame = pd.read_json(ROOT / "results" / "phase2_formal_test_v2.jsonl", lines=True)
    frame = frame.loc[frame["algorithm"] == "active_probe_risk_aware"]
    rows = []
    for _, row in frame.iterrows():
        scenario = Phase2Scenario(**json.loads(row["scenario"]))
        env = build_phase2_env(scenario)
        env.reset(scenario.seed)
        for action_index, action in enumerate(json.loads(row["actions"])):
            if action["type"] != "probe":
                continue
            result = replay_probe(env, action)
            rows.append(
                {
                    "scenario_id": row["scenario_id"],
                    "action_index": action_index,
                    **result,
                }
            )
    output = ROOT / "results" / "phase3_probe_risk_audit.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
