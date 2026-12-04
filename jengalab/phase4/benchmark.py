"""Phase-4 same-block probe-decision-extract benchmark."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from jengalab.phase2 import Phase2Environment
from jengalab.phase2.actions import ExtractAction, ProbeAction
from jengalab.phase4.contact_probe import probe_with_contacts
from jengalab.phase4.policies import NoProbePolicy, SameBlockDecisionPolicy


@dataclass(frozen=True)
class Phase4Scenario:
    scenario_id: str
    seed: int
    split: str
    friction_mean: float = 0.5
    friction_std: float = 0.15
    mass_relative_std: float = 0.0
    perturbation: float = 0.001


def build_env(scenario: Phase4Scenario) -> Phase2Environment:
    return Phase2Environment(
        {
            "physics": {"timestep_s": 0.002, "contact": {"friction": scenario.friction_mean}},
            "randomization": {
                "friction_std": scenario.friction_std,
                "friction_min": 0.05,
                "friction_max": 1.2,
                "mass_relative_std": scenario.mass_relative_std,
            },
            "initial_state": {
                "position_perturbation_m": scenario.perturbation,
                "rotation_perturbation_rad": scenario.perturbation / 0.075,
            },
        }
    )


def _abort_result(observation: Any, reason: str) -> dict[str, Any]:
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
        "sim_time": float(observation.time_s),
        "failure_reason": reason,
        "peak_force": 0.0,
        "peak_friction_ratio": 0.0,
    }


def run_episode(
    env: Phase2Environment,
    scenario: Phase4Scenario,
    policy: SameBlockDecisionPolicy,
    threshold: float = 0.62,
) -> dict[str, Any]:
    wall_start = time.perf_counter()
    observation = env.reset(seed=scenario.seed)
    probe_summary = None
    decision = None
    if isinstance(policy, NoProbePolicy):
        decision = policy.decide(None, threshold)
        final = env.execute_extraction(
            ExtractAction(51, 1, 0.02, 0.35, 3.0),
            max_seconds=8.0,
            safety_displacement=0.015,
        )
    else:
        probe = probe_with_contacts(env, ProbeAction(51, 1, 0.22, 0.45))
        probe_summary = {
            "duration_s": probe.duration,
            "force_at_1mm_target_displacement_n": probe.force_at_1mm_target_displacement,
            "max_target_displacement_m": probe.max_target_displacement,
            "max_non_target_displacement_m": probe.max_non_target_displacement,
            "target_limit_reached": probe.target_limit_reached,
            "non_target_safety_violation": probe.non_target_safety_violation,
            "structural_collapse": probe.structural_collapse,
            "contacts": [asdict(contact) for contact in probe.contacts],
        }
        decision = policy.decide(probe, threshold)
        if decision.extract and not probe.structural_collapse and not probe.non_target_safety_violation:
            final = env.execute_extraction(
                ExtractAction(51, 1, 0.02, 0.35, 3.0),
                max_seconds=8.0,
                safety_displacement=0.015,
            )
        else:
            reason = "probe_failure" if probe.structural_collapse or probe.non_target_safety_violation else "risk_abstention"
            final = _abort_result(env.observe(), reason)
            if probe.non_target_safety_violation:
                final["safety_violation"] = True
            if probe.structural_collapse:
                final["structural_collapse"] = True
                final["collapse"] = True
    return {
        "scenario_id": scenario.scenario_id,
        "seed": scenario.seed,
        "split": scenario.split,
        "policy": type(policy).__name__,
        "threshold": threshold,
        **final,
        "probe": probe_summary,
        "decision": None if decision is None else asdict(decision),
        "wall_time": time.perf_counter() - wall_start,
    }


def write_jsonl(rows: list[dict[str, Any]], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
