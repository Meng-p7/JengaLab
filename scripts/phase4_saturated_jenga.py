"""Fresh Jenga saturated-contact experiment with anchor-assisted recovery."""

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


MIX_ENUM = {"max": 0, "geometric": 1}


def mixed(rule: str, a: float, b: float) -> float:
    return max(a, b) if rule == "max" else math.sqrt(a * b)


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
        block_id: float(env._env.model.geom_friction[env._env.blocks[block_id].geom_id, 0])
        for block_id in env.block_ids
    }
    table_mu = float(env._env.model.geom_friction[0, 0])
    result = probe_saturated_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
    contacts = []
    for contact in result.contacts:
        other_mu = table_mu if contact.other_block == -1 else true[contact.other_block]
        contacts.append(
            {
                "other_block": contact.other_block,
                "observed_ratio": contact.observed_ratio,
                "tangent_l1_ratio": contact.tangent_l1_ratio,
                "tangent_norm_ratio": contact.tangent_norm_ratio,
                "tangent_max_component_ratio": contact.tangent_max_component_ratio,
                "cone_type": contact.cone_type,
                "condim": contact.condim,
                "contact_id": contact.contact_id,
                "effective_friction": contact.effective_friction,
                "slip_speed": contact.slip_speed,
                "normal_force": contact.normal_force,
                "tangent_force": contact.tangent_force,
                "other_true_friction": other_mu,
                "expected_mixed_friction": mixed(rule, true[51], other_mu),
            }
        )
    ratios = [item["observed_ratio"] for item in contacts]
    aggregate = max(ratios) if ratios else None
    upper = min(ratios) if ratios else None
    anchor = next((item for item in contacts if item["other_block"] == 48), None)
    anchor_recovery = None
    if anchor is not None and rule == "geometric":
        anchor_recovery = anchor["observed_ratio"] ** 2 / anchor["other_true_friction"]
    best_anchor_recovery = None
    if rule == "geometric" and contacts:
        best = max(contacts, key=lambda item: item["normal_force"])
        best_anchor_recovery = best["observed_ratio"] ** 2 / best["other_true_friction"]
    return {
        "rule": rule,
        "seed": seed,
        "true_target_friction": true[51],
        "table_friction": table_mu,
        "aggregate_ratio": aggregate,
        "saturated_upper_bound": upper,
        "anchor_48_recovery": anchor_recovery,
        "best_anchor_recovery": best_anchor_recovery,
        "probe": {
            "duration_s": result.duration,
            "force_at_1mm_target_displacement_n": result.force_at_1mm_target_displacement,
            "max_target_displacement_m": result.max_target_displacement,
            "max_non_target_displacement_m": result.max_non_target_displacement,
            "target_limit_reached": result.target_limit_reached,
            "non_target_safety_violation": result.non_target_safety_violation,
            "structural_collapse": result.structural_collapse,
            "contacts": contacts,
        },
    }


def main() -> int:
    tasks = [(rule, seed) for rule in MIX_ENUM for seed in range(44001, 44025)]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    output = ROOT / "results" / "phase4_saturated_jenga.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
