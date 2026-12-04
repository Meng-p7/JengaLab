"""Deterministic Phase-2 scenarios and leak-free active-experiment runner."""

from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

import numpy as np

from .actions import AbortAction, ExtractAction, ProbeAction, RetreatAction
from .policies import PHASE2_POLICIES, OracleFrictionPolicy, OracleRiskAwarePolicy, Phase2Policy


@dataclass(frozen=True)
class Phase2Scenario:
    scenario_id: str
    seed: int
    policy_seed: int
    split: str
    tier: str
    friction_mean: float
    friction_std: float
    mass_relative_std: float
    perturbation: float
    replicate: int = 0
    timestep: float = 0.002
    solver_iterations: int = 100


def _derive_seed(master: int, split: str, tier: str, index: int, replicate: int, substream: str) -> int:
    payload = f"JENGALAB_PHASE2/{master}/{split}/{tier}/{index}/{replicate}/{substream}"
    return int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:8], "little")


def generate_phase2_scenarios(
    split: str,
    count: int,
    master_seed: int,
    replicate: int = 0,
) -> list[Phase2Scenario]:
    if split not in {"train", "dev", "test", "ood"}:
        raise ValueError(f"Unknown split: {split}")
    if count < 0:
        raise ValueError("count must be non-negative")
    scenarios = []
    for index in range(count):
        if split == "ood":
            tier = ("ood_low", "ood_high")[index % 2]
            friction_mean = 0.20 if tier == "ood_low" else 0.80
            friction_std = 0.12
            mass_relative_std = 0.10
            perturbation = 0.003
        else:
            tier = ("low", "mid", "high")[index % 3]
            friction_mean = {"low": 0.30, "mid": 0.50, "high": 0.70}[tier]
            friction_std = 0.08
            mass_relative_std = 0.0
            perturbation = 0.001
        seed = _derive_seed(master_seed, split, tier, index, replicate, "environment")
        policy_seed = _derive_seed(master_seed, split, tier, index, replicate, "policy")
        scenarios.append(
            Phase2Scenario(
                scenario_id=f"{split}-{tier}-{index:03d}-r{replicate}",
                seed=seed,
                policy_seed=policy_seed,
                split=split,
                tier=tier,
                friction_mean=friction_mean,
                friction_std=friction_std,
                mass_relative_std=mass_relative_std,
                perturbation=perturbation,
                replicate=replicate,
            )
        )
    return scenarios


def build_phase2_env(scenario: Phase2Scenario):
    from jengalab.phase2.environment import Phase2Environment
    from jengalab.simulation import load_config

    config = load_config(
        {
            "physics": {
                "timestep_s": scenario.timestep,
                "solver_iterations": scenario.solver_iterations,
                "contact": {"friction": scenario.friction_mean},
            },
            "initial_state": {
                "position_perturbation_m": scenario.perturbation,
                "rotation_perturbation_rad": scenario.perturbation / 0.075,
            },
            "randomization": {
                "mass_relative_std": scenario.mass_relative_std,
                "friction_std": scenario.friction_std,
                "friction_min": 0.05,
                "friction_max": 1.2,
            },
        }
    )
    return Phase2Environment(config=config)


def _validate_action(action: Any, observation: Any) -> None:
    if isinstance(action, (RetreatAction, AbortAction)):
        return
    if not isinstance(action, (ProbeAction, ExtractAction)):
        raise TypeError(f"Unsupported action: {type(action)!r}")
    if action.block_id not in {block.block_id for block in observation.blocks}:
        raise ValueError(f"Action references unknown block: {action.block_id}")
    if action.direction not in (-1, 1):
        raise ValueError("Action direction must be -1 or +1")
    if isinstance(action, ProbeAction):
        if action.peak_force <= 0 or action.duration <= 0:
            raise ValueError("Probe force and duration must be positive")
    else:
        if action.target_speed <= 0 or action.max_force <= 0:
            raise ValueError("Extraction speed and force must be positive")


def run_phase2_episode(
    env: Any,
    scenario: Phase2Scenario,
    policy: Phase2Policy,
    max_actions: int = 4,
    max_extract_seconds: float = 8.0,
    safety_displacement: float = 0.015,
    probe_target_displacement: float = 0.010,
) -> dict[str, Any]:
    wall_start = time.perf_counter()
    observation = env.reset(seed=scenario.seed)
    if isinstance(policy, (OracleFrictionPolicy, OracleRiskAwarePolicy)):
        oracle = {
            int(block_id): float(env._env.model.geom_friction[env._env.blocks[int(block_id)].geom_id, 0])
            for block_id in env.block_ids
        }
        policy.set_oracle(oracle)
    policy.reset(observation)
    rng = np.random.default_rng(scenario.policy_seed)
    actions: list[dict[str, Any]] = []
    final: dict[str, Any] | None = None
    for _ in range(max_actions):
        action = policy.act(observation, rng)
        _validate_action(action, observation)
        if isinstance(action, ProbeAction):
            result = env.execute_probe(action, max_target_displacement=probe_target_displacement)
            actions.append({"type": "probe", **asdict(action), "result": asdict(result)})
            observation = env.observe()
        elif isinstance(action, ExtractAction):
            final = env.execute_extraction(
                action,
                max_seconds=max_extract_seconds,
                safety_displacement=safety_displacement,
            )
            actions.append({"type": "extract", **asdict(action)})
            observation = env.observe()
            break
        elif isinstance(action, AbortAction):
            actions.append({"type": "abort", "reason": "risk_abstention"})
            final = {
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
                "failure_reason": "risk_abstention",
                "peak_force": 0.0,
                "peak_friction_ratio": 0.0,
            }
            observation = env.observe()
            break
        else:
            env.settle(0.2)
            actions.append({"type": "retreat"})
            observation = env.observe()
    if final is None:
        final = {
            "success": False,
            "collapse": False,
            "target_extracted": False,
            "target_clearance": 0.0,
            "final_target_clearance": 0.0,
            "non_target_max_displacement": 0.0,
            "tower_height_loss": 0.0,
            "max_tilt_deg": 0.0,
            "extraction_time": 0.0,
            "sim_time": observation.time_s,
            "failure_reason": "action_budget_exhausted",
            "peak_force": 0.0,
            "peak_friction_ratio": 0.0,
        }
    row = {
        "scenario_id": scenario.scenario_id,
        "seed": scenario.seed,
        "policy_seed": scenario.policy_seed,
        "split": scenario.split,
        "tier": scenario.tier,
        "replicate": scenario.replicate,
        "algorithm": policy.name,
        **final,
        "probe_count": sum(item["type"] == "probe" for item in actions),
        "wall_time": time.perf_counter() - wall_start,
        "actions": json.dumps(actions, sort_keys=True),
        "policy_report": json.dumps(policy.report(), sort_keys=True),
        "scenario": json.dumps(asdict(scenario), sort_keys=True),
    }
    return row


def _run_phase2_task(payload: tuple[Phase2Scenario, str, dict[str, Any]]) -> dict[str, Any]:
    scenario, algorithm, kwargs = payload
    env = build_phase2_env(scenario)
    policy = PHASE2_POLICIES[algorithm]()
    return run_phase2_episode(env, scenario, policy, **kwargs)


class Phase2Runner:
    def __init__(self, output_path: str | Path, env_factory: Callable[[Phase2Scenario], Any] | None = None):
        self.output_path = Path(output_path)
        self.env_factory = env_factory or build_phase2_env

    def run(
        self,
        scenarios: Iterable[Phase2Scenario],
        algorithms: Iterable[str],
        max_actions: int = 4,
        max_extract_seconds: float = 8.0,
        safety_displacement: float = 0.015,
        probe_target_displacement: float = 0.010,
    ) -> list[dict[str, Any]]:
        algorithms = list(algorithms)
        unknown = set(algorithms) - set(PHASE2_POLICIES)
        if unknown:
            raise ValueError(f"Unknown algorithms: {sorted(unknown)}")
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        rows = []
        with self.output_path.open("a", encoding="utf-8") as handle:
            for scenario in scenarios:
                for algorithm in algorithms:
                    env = self.env_factory(scenario)
                    policy = PHASE2_POLICIES[algorithm]()
                    row = run_phase2_episode(
                        env,
                        scenario,
                        policy,
                        max_actions=max_actions,
                        max_extract_seconds=max_extract_seconds,
                        safety_displacement=safety_displacement,
                        probe_target_displacement=probe_target_displacement,
                    )
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
                    handle.flush()
                    rows.append(row)
        return rows

    def run_parallel(
        self,
        scenarios: Iterable[Phase2Scenario],
        algorithms: Iterable[str],
        workers: int = 4,
        max_actions: int = 4,
        max_extract_seconds: float = 8.0,
        safety_displacement: float = 0.015,
        probe_target_displacement: float = 0.010,
    ) -> list[dict[str, Any]]:
        algorithms = list(algorithms)
        unknown = set(algorithms) - set(PHASE2_POLICIES)
        if unknown:
            raise ValueError(f"Unknown algorithms: {sorted(unknown)}")
        if workers <= 0:
            raise ValueError("workers must be positive")
        tasks = [
            (
                scenario,
                algorithm,
                {
                    "max_actions": max_actions,
                    "max_extract_seconds": max_extract_seconds,
                    "safety_displacement": safety_displacement,
                    "probe_target_displacement": probe_target_displacement,
                },
            )
            for scenario in scenarios
            for algorithm in algorithms
        ]
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        rows = []
        with ProcessPoolExecutor(max_workers=workers) as executor:
            for row in executor.map(_run_phase2_task, tasks):
                with self.output_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
                rows.append(row)
        return rows
