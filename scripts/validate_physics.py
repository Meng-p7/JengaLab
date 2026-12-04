"""Run reproducible CPU-only physics checks and write a JSON evidence report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import sys
import time
from typing import Any

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab import JengaEnvironment, load_config  # noqa: E402

TOP_BLOCK = 53
SEED = 20261204


def _json_value(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.floating, float)):
        return float(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    return value


def _copy_mapping(config):
    return json.loads(json.dumps(config.to_dict()))


def run_static(config) -> dict[str, Any]:
    started = time.perf_counter()
    env = JengaEnvironment(config)
    env.reset(SEED)
    metrics = env.settle(2.5)
    collapse = env.get_collapse_metrics()
    result = {
        "duration_s": 2.5,
        "elapsed_time_s": time.perf_counter() - started,
        "metrics": metrics,
        "collapse_metrics": collapse,
        "contact_summary": env.contact_summary(),
        "pass": bool(
            metrics["finite"]
            and metrics["fallen_count"] == 0
            and metrics["max_tilt_deg"] < 0.1
            and metrics["com_inside_support"]
            and metrics["active_contacts"] > 50
        ),
    }
    return result


def run_extraction(config) -> dict[str, Any]:
    started = time.perf_counter()
    env = JengaEnvironment(config)
    env.reset(SEED)
    env.settle(0.2)
    before = env.get_block_state(TOP_BLOCK)["position"].copy()
    force = [0.0, 0.20, 0.0]
    env.apply_extraction_wrench(TOP_BLOCK, force)
    env.settle(0.25)
    after = env.get_block_state(TOP_BLOCK)
    displacement = float(np.linalg.norm(after["position"] - before))
    result = {
        "block_id": TOP_BLOCK,
        "force_n": force,
        "torque_nm": [0.0, 0.0, 0.0],
        "duration_s": 0.25,
        "elapsed_time_s": time.perf_counter() - started,
        "displacement_m": displacement,
        "final_linear_speed_mps": float(np.linalg.norm(after["linear_velocity"])),
        "final_applied_force_n": after["applied_force"],
        "metrics": env.get_tower_metrics(),
        "pass": bool(displacement > 0.02 and np.linalg.norm(after["linear_velocity"]) > 0.01),
    }
    env.clear_wrenches()
    return result


def run_slide(config, force_n: float, frictionless: bool = False) -> dict[str, Any]:
    started = time.perf_counter()
    local_config = config
    if frictionless:
        mapping = _copy_mapping(config)
        mapping["physics"]["contact"].update(
            {"friction": 0.0, "torsion_friction": 0.0, "rolling_friction": 0.0}
        )
        local_config = load_config(mapping)
    env = JengaEnvironment(local_config)
    env.reset(SEED)
    env.settle(0.3)
    before = env.get_block_state(TOP_BLOCK)["position"].copy()
    env.apply_extraction_wrench(TOP_BLOCK, [0.0, force_n, 0.0])
    env.settle(0.25)
    after = env.get_block_state(TOP_BLOCK)
    result = {
        "block_id": TOP_BLOCK,
        "force_n": force_n,
        "duration_s": 0.25,
        "frictionless": frictionless,
        "elapsed_time_s": time.perf_counter() - started,
        "displacement_m": float(np.linalg.norm(after["position"] - before)),
        "final_linear_speed_mps": float(np.linalg.norm(after["linear_velocity"])),
        "active_contacts": env.active_contacts,
        "finite": env.is_finite(),
    }
    return result


def run_friction_check(config) -> dict[str, Any]:
    low = run_slide(config, 0.08)
    high = run_slide(config, 0.25)
    frictionless = run_slide(config, 0.25, frictionless=True)
    ratio = high["displacement_m"] / max(low["displacement_m"], 1.0e-15)
    friction_reduction = 1.0 - high["displacement_m"] / max(
        frictionless["displacement_m"], 1.0e-15
    )
    return {
        "below_nominal_static_threshold": low,
        "above_nominal_static_threshold": high,
        "frictionless_reference": frictionless,
        "high_to_low_displacement_ratio": ratio,
        "friction_displacement_reduction_fraction": friction_reduction,
        "nominal_static_threshold_n": config.blocks.mass_kg * config.physics.contact.friction
        * abs(config.physics.gravity_mps2[2]),
        "pass": bool(
            low["finite"]
            and high["finite"]
            and frictionless["finite"]
            and low["displacement_m"] < 0.01
            and high["displacement_m"] > 0.05
            and ratio > 5.0
            and high["displacement_m"] < 0.8 * frictionless["displacement_m"]
        ),
    }


def run_determinism(config) -> dict[str, Any]:
    started = time.perf_counter()
    env = JengaEnvironment(config)
    env.reset(SEED)
    initial_qpos = env.data.qpos.copy()
    env.settle(0.1)
    first_rollout = env.data.qpos.copy()
    env.reset(SEED)
    reset_difference = float(np.max(np.abs(env.data.qpos - initial_qpos)))
    env.settle(0.1)
    rollout_difference = float(np.max(np.abs(env.data.qpos - first_rollout)))
    return {
        "seed": SEED,
        "elapsed_time_s": time.perf_counter() - started,
        "reset_max_abs_qpos_difference": reset_difference,
        "rollout_max_abs_qpos_difference": rollout_difference,
        "pass": reset_difference == 0.0 and rollout_difference == 0.0,
    }


def run_sensitivity(config) -> list[dict[str, Any]]:
    cases = [
        ("newton_dt_0.001", 0.001, "Newton"),
        ("newton_dt_0.002", 0.002, "Newton"),
        ("newton_dt_0.004", 0.004, "Newton"),
        ("cg_dt_0.001", 0.001, "CG"),
        ("pgs_dt_0.001", 0.001, "PGS"),
    ]
    results: list[dict[str, Any]] = []
    for name, timestep, solver in cases:
        started = time.perf_counter()
        mapping = _copy_mapping(config)
        mapping["physics"]["timestep_s"] = timestep
        mapping["physics"]["solver"] = solver
        env = JengaEnvironment(load_config(mapping))
        env.reset(SEED)
        env.settle(0.3)
        before = env.get_block_state(TOP_BLOCK)["position"].copy()
        env.apply_extraction_wrench(TOP_BLOCK, [0.0, 0.20, 0.0])
        env.settle(0.2)
        displacement = float(np.linalg.norm(env.get_block_state(TOP_BLOCK)["position"] - before))
        env.clear_wrenches()
        env.settle(0.3)
        metrics = env.get_tower_metrics()
        results.append(
            {
                "name": name,
                "timestep_s": timestep,
                "solver": solver,
                "elapsed_time_s": time.perf_counter() - started,
                "block_displacement_m": displacement,
                "fallen_count": metrics["fallen_count"],
                "max_tilt_deg": metrics["max_tilt_deg"],
                "active_contacts": metrics["active_contacts"],
                "finite": metrics["finite"],
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "physics_validation.json")
    args = parser.parse_args()
    started = time.perf_counter()
    config = load_config(args.config)
    static = run_static(config)
    extraction = run_extraction(config)
    friction = run_friction_check(config)
    determinism = run_determinism(config)
    sensitivity = run_sensitivity(config)
    checks = {
        "static_stack": static["pass"],
        "extraction": extraction["pass"],
        "sliding_friction": friction["pass"],
        "deterministic_reset": determinism["pass"],
        "sensitivity_finite_states": all(item["finite"] for item in sensitivity),
    }
    report = {
        "schema_version": 1,
        "environment": {
            "python": platform.python_version(),
            "mujoco": mujoco.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
            "device": "CPU",
        },
        "seed": SEED,
        "elapsed_time_s": time.perf_counter() - started,
        "config": config.to_dict(),
        "defaults_status": "PROVISIONAL pending literature calibration",
        "measured_values": {
            "static_stack": static,
            "extraction": extraction,
            "sliding_friction": friction,
            "determinism": determinism,
            "timestep_solver_sensitivity": sensitivity,
        },
        "checks": checks,
        "all_passed": all(checks.values()),
        "limitations": [
            "Mass, friction, contact, and solver defaults are provisional and not calibrated to physical Jenga blocks.",
            "The support polygon is a proxy formed from near-table block footprints, not a contact-force or quasistatic feasibility analysis.",
            "The sliding-friction experiment uses the top block and a horizontal force; it is not a material tribology measurement.",
            "Timestep/solver cases are a local sensitivity check, not a convergence proof or cross-platform bitwise determinism guarantee.",
            "Extraction is a sustained world-frame wrench on one block, not a learned or real-robot extraction policy.",
            "Static validation covers 2.5 seconds and does not establish long-term stability, fatigue, or damage behavior.",
            "Results are from MuJoCo rigid-body contact simulation only; no real-world force/trajectory data were used.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(_json_value(report), indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {"output": str(args.output), "checks": checks, "all_passed": report["all_passed"]},
            indent=2,
        )
    )
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
