"""Sensitivity of saturated-contact identification to solver/contact settings."""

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
from jengalab.phase4.saturated_probe import probe_saturated_contacts


CONDITIONS = [
    ("baseline", 0.002, "Newton", 0.020, 0.020),
    ("dt001", 0.001, "Newton", 0.020, 0.020),
    ("dt004", 0.004, "Newton", 0.020, 0.020),
    ("solver_cg", 0.002, "CG", 0.020, 0.020),
    ("solref010", 0.002, "Newton", 0.010, 0.020),
    ("solref040", 0.002, "Newton", 0.040, 0.020),
    ("mass015", 0.002, "Newton", 0.020, 0.015),
    ("mass025", 0.002, "Newton", 0.020, 0.025),
]
MIX_ENUM = {"max": 0, "geometric": 1}


def run_one(payload):
    condition, rule, seed, timestep, solver, solref, mass = payload
    env = Phase2Environment(
        {
            "physics": {
                "timestep_s": timestep,
                "solver": solver,
                "contact": {"friction": 0.5, "solref": [solref, 1.0]},
            },
            "blocks": {"mass_kg": mass},
            "randomization": {"friction_std": 0.15, "friction_min": 0.05, "friction_max": 1.2},
            "initial_state": {"position_perturbation_m": 0.001, "rotation_perturbation_rad": 0.001 / 0.075},
        }
    )
    env.reset(seed)
    env._env.model.opt.fricmix = MIX_ENUM[rule]
    true = {
        block_id: float(env._env.model.geom_friction[env._env.blocks[block_id].geom_id, 0])
        for block_id in env.block_ids
    }
    table_mu = float(env._env.model.geom_friction[0, 0])
    result = probe_saturated_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
    errors = []
    anchor_recovery = None
    upper_bound = None
    for contact in result.contacts:
        other_mu = table_mu if contact.other_block == -1 else true[contact.other_block]
        expected = max(true[51], other_mu) if rule == "max" else math.sqrt(true[51] * other_mu)
        errors.append(abs(contact.observed_ratio - expected))
        if rule == "geometric" and contact.other_block == 48:
            anchor_recovery = contact.observed_ratio ** 2 / other_mu
        if rule == "max":
            upper_bound = contact.observed_ratio if upper_bound is None else min(upper_bound, contact.observed_ratio)
    return {
        "condition": condition,
        "rule": rule,
        "seed": seed,
        "timestep": timestep,
        "solver": solver,
        "solref": solref,
        "mass": mass,
        "true_target_friction": true[51],
        "anchor_recovery": anchor_recovery,
        "upper_bound": upper_bound,
        "contact_mae": float(np.mean(errors)) if errors else None,
        "cone_type": result.contacts[0].cone_type if result.contacts else None,
        "condim": result.contacts[0].condim if result.contacts else None,
        "n_saturated_contacts": len(result.contacts),
        "probe_duration_s": result.duration,
        "max_non_target_displacement_m": result.max_non_target_displacement,
        "structural_collapse": result.structural_collapse,
    }


def main() -> int:
    tasks = [
        (condition, rule, seed, timestep, solver, solref, mass)
        for condition, timestep, solver, solref, mass in CONDITIONS
        for rule in MIX_ENUM
        for seed in range(48001, 48007)
    ]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    output = ROOT / "results" / "phase4_saturated_sensitivity.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
