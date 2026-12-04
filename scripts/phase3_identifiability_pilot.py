"""Phase-3 pilot: identifiability of friction from bounded contact probes."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ProbeAction


CONDITIONS = [
    ("baseline_mu030", 0.30, 0.002, "Newton", 0.020, 0.020),
    ("baseline_mu050", 0.50, 0.002, "Newton", 0.020, 0.020),
    ("baseline_mu070", 0.70, 0.002, "Newton", 0.020, 0.020),
    ("dt001", 0.50, 0.001, "Newton", 0.020, 0.020),
    ("dt004", 0.50, 0.004, "Newton", 0.020, 0.020),
    ("solver_cg", 0.50, 0.002, "CG", 0.020, 0.020),
    ("solref010", 0.50, 0.002, "Newton", 0.010, 0.020),
    ("solref040", 0.50, 0.002, "Newton", 0.040, 0.020),
    ("mass015", 0.50, 0.002, "Newton", 0.020, 0.015),
    ("mass025", 0.50, 0.002, "Newton", 0.020, 0.025),
]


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
    result = env.execute_probe(ProbeAction(51, 1, 0.22, 0.45), max_target_displacement=0.010)
    return {
        "condition": name,
        "true_friction": mu,
        "timestep": timestep,
        "solver": solver,
        "solref_time_constant": solref,
        "true_mass": mass,
        "seed": seed,
        "duration_s": result.duration,
        "slip_force_n": result.slip_force,
        "max_target_displacement_m": result.max_target_displacement,
        "max_friction_ratio": result.max_friction_ratio,
        "target_limit_hit": result.aborted,
        "structural_collapse": result.structural_collapse,
    }


def main() -> int:
    tasks = [
        (*condition, seed)
        for condition in CONDITIONS
        for seed in (33001, 33002, 33003)
    ]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    output = ROOT / "results" / "phase3_identifiability_pilot.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
