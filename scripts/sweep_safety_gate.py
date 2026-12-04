"""Dev-only sweep of the support-aware early safety-stop threshold."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.benchmark import Scenario, generate_scenarios, run_episode
from jengalab.policies import StaticComPolicy, SupportAwarePolicy
from jengalab.simulation import JengaEnvironment, load_config


def build_env(scenario: Scenario) -> JengaEnvironment:
    return JengaEnvironment(
        load_config(
            {
                "physics": {
                    "timestep_s": scenario.timestep,
                    "solver_iterations": scenario.solver_iterations,
                    "contact": {"friction": scenario.friction},
                },
                "initial_state": {
                    "position_perturbation_m": scenario.perturbation,
                    "rotation_perturbation_rad": scenario.perturbation / 0.075,
                },
                "randomization": {
                    "mass_relative_std": scenario.mass_jitter,
                    "friction_std": scenario.friction_std,
                },
            }
        )
    )


def code_version() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["train", "dev"], default="dev")
    parser.add_argument("--count", type=int, default=6)
    parser.add_argument("--start-seed", type=int, default=10000)
    parser.add_argument("--thresholds", nargs="+", type=float, default=[0.005, 0.010, 0.015, 0.020])
    parser.add_argument("--policy", choices=["support_aware", "static_com"], default="support_aware")
    parser.add_argument("--target-speed", type=float, default=0.01)
    parser.add_argument("--lift-fraction", type=float, default=0.20)
    parser.add_argument("--max-force", type=float, default=2.0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-seconds", type=float, default=8.0)
    args = parser.parse_args()
    if any(threshold <= 0 or threshold >= 0.025 for threshold in args.thresholds):
        raise ValueError("thresholds must be between 0 and the 0.025 m collapse threshold")

    scenarios = generate_scenarios(args.split, args.count, args.start_seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    results = []
    with args.output.open("w", encoding="utf-8") as handle:
        for scenario in scenarios:
            for threshold in args.thresholds:
                if args.policy == "support_aware":
                    policy = SupportAwarePolicy(
                        abort_displacement=threshold,
                        target_speed=args.target_speed,
                        lift_fraction=args.lift_fraction,
                        max_force=args.max_force,
                    )
                else:
                    policy = StaticComPolicy(
                        target_speed=args.target_speed,
                        lift_fraction=args.lift_fraction,
                        max_force=args.max_force,
                        safety_abort_displacement=threshold,
                    )
                policy.name = f"{args.policy}_{int(round(threshold * 1000))}mm"
                result = run_episode(
                    build_env(scenario),
                    scenario,
                    policy,
                    max_seconds=args.max_seconds,
                    settle_seconds=1.0,
                )
                handle.write(json.dumps(result.to_row(), sort_keys=True) + "\n")
                handle.flush()
                results.append(result)
                print(
                    f"{scenario.scenario_id} {policy.name} success={result.success} "
                    f"collapse={result.collapse} reason={result.failure_reason}",
                    flush=True,
                )

    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version": code_version(),
        "benchmark_version": "1.0.0-draft",
        "formal_test": False,
        "split": args.split,
        "scenario_count": len(scenarios),
        "episode_count": len(results),
        "policy": args.policy,
        "controller": {
            "target_speed_mps": args.target_speed,
            "lift_fraction": args.lift_fraction,
            "max_force_n": args.max_force,
        },
        "thresholds_m": args.thresholds,
        "success_count": sum(result.success for result in results),
        "collapse_count": sum(result.collapse for result in results),
        "safety_abort_count": sum(result.failure_reason == "safety_abort" for result in results),
    }
    args.output.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
