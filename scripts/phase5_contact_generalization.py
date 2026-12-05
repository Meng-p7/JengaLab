"""Run Phase-5 multi-target, multi-direction online-saturation experiments."""

from __future__ import annotations

import argparse
import gzip
import hashlib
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
from jengalab.phase4.contact_trace import probe_with_traces
from jengalab.phase5.online_saturation import DETECTORS, detect_saturation


MIX_ENUM = {"max": 0, "geometric": 1}
TARGETS = (51, 52, 53)
DIRECTIONS = (-1, 1)


def mixed(rule: str, a: float, b: float) -> float:
    return max(a, b) if rule == "max" else math.sqrt(a * b)


def _code_hash() -> dict[str, str]:
    paths = (
        Path(__file__),
        ROOT / "jengalab" / "phase4" / "contact_trace.py",
        ROOT / "jengalab" / "phase5" / "online_saturation.py",
    )
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def run_one(payload):
    rule, target, direction, seed, full_traces = payload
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
    anchor = target - 3
    action = ProbeAction(target, direction, 0.22, 0.45)
    trace = probe_with_traces(env, action)
    detectors = detect_saturation(trace.traces)
    expected_by_neighbor: dict[int, float] = {}
    trace_rows = []
    for point in trace.traces:
        other_mu = table_mu if point.other_block == -1 else true[point.other_block]
        expected_by_neighbor[point.other_block] = mixed(rule, true[target], other_mu)
        if full_traces:
            trace_rows.append(
                {
                    "observable": {
                        "time_s": point.time_s,
                        "other_block": point.other_block,
                        "ratio_t1_over_normal": point.ratio,
                        "tangent_l1_ratio": point.tangent_l1_ratio,
                        "tangent_norm_ratio": point.tangent_norm_ratio,
                        "tangent_max_component_ratio": point.tangent_max_component_ratio,
                        "cone_ratio": point.cone_ratio,
                        "cone_type": point.cone_type,
                        "condim": point.condim,
                        "contact_id": point.contact_id,
                        "contact_pos": point.contact_pos,
                        "contact_frame": point.contact_frame,
                        "effective_friction": point.effective_friction,
                        "slip_speed": point.slip_speed,
                        "normal_force": point.normal_force,
                        "tangent_1": point.tangent_1,
                        "tangent_2": point.tangent_2,
                    },
                    "oracle": {
                        "other_true_friction": other_mu,
                        "expected_mixed_friction": expected_by_neighbor[point.other_block],
                    },
                }
            )
    detector_rows = {}
    for name in DETECTORS:
        result = detectors[name]
        errors = [
            abs(value - expected_by_neighbor[neighbor])
            for neighbor, value in result.selected_max.items()
        ]
        detector_rows[name] = {
            **result.as_dict(),
            "n_selected_neighbors": len(result.selected_max),
            "neighbor_max_mae": float(np.mean(errors)) if errors else None,
            "neighbor_max_max_abs_error": float(np.max(errors)) if errors else None,
            "anchor_selected": anchor in result.selected_max,
        }
    return {
        "rule": rule,
        "target": target,
        "direction": direction,
        "seed": seed,
        "metadata": {
            "cone_type": "elliptic" if int(env._env.model.opt.cone) == int(mujoco.mjtCone.mjCONE_ELLIPTIC) else "pyramidal",
            "cone_enum": int(env._env.model.opt.cone),
            "condim": int(env._env.model.geom_condim[0]),
            "timestep_s": float(env._env.model.opt.timestep),
            "solver_enum": int(env._env.model.opt.solver),
            "fricmix_enum": int(env._env.model.opt.fricmix),
            "action": {
                "block_id": action.block_id,
                "direction": action.direction,
                "peak_force_n": action.peak_force,
                "duration_s": action.duration,
            },
            "code_sha256": _code_hash(),
        },
        "observable": {
            "detectors": detector_rows,
            "probe": {
                "duration_s": trace.duration,
                "force_at_1mm_target_displacement_n": trace.force_at_1mm_target_displacement,
                "max_target_displacement_m": trace.max_target_displacement,
                "max_non_target_displacement_m": trace.max_non_target_displacement,
                "target_limit_reached": trace.target_limit_reached,
                "non_target_safety_violation": trace.non_target_safety_violation,
                "structural_collapse": trace.structural_collapse,
                "n_trace_points": len(trace.traces),
            },
        },
        "oracle": {
            "true_target_friction": true[target],
            "table_friction": table_mu,
            "anchor_block": anchor,
            "anchor_true_friction": true[anchor],
            "neighbor_expected": {str(key): float(value) for key, value in sorted(expected_by_neighbor.items())},
        },
        "traces": trace_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-seed", type=int, default=61004)
    parser.add_argument("--count", type=int, default=24)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--no-full-traces", action="store_true")
    args = parser.parse_args()
    tasks = [
        (rule, target, direction, seed, not args.no_full_traces)
        for rule in MIX_ENUM
        for target in TARGETS
        for direction in DIRECTIONS
        for seed in range(args.start_seed, args.start_seed + args.count)
    ]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
    if args.output.suffix == ".gz":
        with gzip.open(args.output, "wt", encoding="utf-8") as handle:
            handle.write(text)
    else:
        args.output.write_text(text, encoding="utf-8")
    print(json.dumps({"rows": len(rows), "output": str(args.output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
