"""Decision-relevance experiment for anchor-assisted geometric friction recovery."""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ExtractAction, ProbeAction
from jengalab.phase4.saturated_probe import probe_saturated_contacts


def build_env(seed: int) -> Phase2Environment:
    env = Phase2Environment(
        {
            "physics": {"timestep_s": 0.002, "contact": {"friction": 0.5}},
            "randomization": {"friction_std": 0.15, "friction_min": 0.05, "friction_max": 1.2},
            "initial_state": {"position_perturbation_m": 0.001, "rotation_perturbation_rad": 0.001 / 0.075},
        }
    )
    env.reset(seed)
    env._env.model.opt.fricmix = 1
    return env


def abort_result(env, reason: str) -> dict:
    return {
        "success": False,
        "safety_violation": False,
        "structural_collapse": False,
        "target_lost": False,
        "stuck": False,
        "timeout": False,
        "harness_error": False,
        "non_finite": False,
        "collapse": False,
        "target_extracted": False,
        "target_clearance": 0.0,
        "final_target_clearance": 0.0,
        "non_target_max_displacement": 0.0,
        "tower_height_loss": 0.0,
        "max_tilt_deg": 0.0,
        "extraction_time": 0.0,
        "sim_time": float(env._env.data.time),
        "failure_reason": reason,
        "peak_force": 0.0,
        "peak_friction_ratio": 0.0,
    }


def run_one(payload):
    method, seed, threshold = payload
    env = build_env(seed)
    true_target = float(env._env.model.geom_friction[env._env.blocks[51].geom_id, 0])
    estimate = None
    probe_summary = None
    result = None
    if method == "no_probe":
        decision = True
    elif method == "oracle_abstain":
        estimate = true_target
        decision = estimate <= threshold
    elif method == "anchor_abstain":
        probe = probe_saturated_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
        anchor = next((contact for contact in probe.contacts if contact.other_block == 48), None)
        if anchor is None:
            result = abort_result(env, "missing_anchor")
            result["safety_violation"] = probe.non_target_safety_violation
            result["structural_collapse"] = probe.structural_collapse
            result["collapse"] = probe.structural_collapse
            return {
                "method": method,
                "seed": seed,
                "threshold": threshold,
                "true_target_friction": true_target,
                "estimate": None,
                "decision": False,
                "probe": None,
                **result,
            }
        anchor_mu = float(env._env.model.geom_friction[env._env.blocks[48].geom_id, 0])
        estimate = anchor.observed_ratio ** 2 / anchor_mu
        decision = estimate <= threshold
        probe_summary = {
            "duration_s": probe.duration,
            "force_at_1mm_target_displacement_n": probe.force_at_1mm_target_displacement,
            "max_target_displacement_m": probe.max_target_displacement,
            "max_non_target_displacement_m": probe.max_non_target_displacement,
            "non_target_safety_violation": probe.non_target_safety_violation,
            "structural_collapse": probe.structural_collapse,
            "anchor_ratio": anchor.observed_ratio,
            "anchor_tangent_l1_ratio": anchor.tangent_l1_ratio,
            "anchor_tangent_norm_ratio": anchor.tangent_norm_ratio,
            "anchor_cone_type": anchor.cone_type,
            "anchor_condim": anchor.condim,
            "anchor_true_friction": anchor_mu,
        }
        if probe.non_target_safety_violation or probe.structural_collapse:
            result = abort_result(env, "probe_failure")
            result["safety_violation"] = probe.non_target_safety_violation
            result["structural_collapse"] = probe.structural_collapse
            result["collapse"] = probe.structural_collapse
            decision = False
        else:
            result = None
    else:
        raise ValueError(method)

    if result is None:
        if decision:
            result = env.execute_extraction(
                ExtractAction(51, 1, 0.02, 0.35, 3.0),
                max_seconds=8.0,
                safety_displacement=0.015,
            )
        else:
            result = abort_result(env, "risk_abstention")
    return {
        "method": method,
        "seed": seed,
        "threshold": threshold,
        "true_target_friction": true_target,
        "estimate": estimate,
        "decision": bool(decision),
        "probe": probe_summary,
        **result,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-seed", type=int, default=49001)
    parser.add_argument("--count", type=int, default=24)
    parser.add_argument("--threshold", type=float, default=0.62)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    tasks = [
        (method, seed, args.threshold)
        for method in ("no_probe", "oracle_abstain", "anchor_abstain")
        for seed in range(args.start_seed, args.start_seed + args.count)
    ]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(args.output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
