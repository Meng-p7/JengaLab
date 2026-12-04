"""Run deterministic JengaBench episodes and append raw JSONL results."""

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

from jengalab.benchmark import BenchmarkRunner, generate_scenarios, load_scenarios
from jengalab.policies import POLICY_REGISTRY


def code_version() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def build_env_factory():
    from jengalab.simulation import JengaEnvironment, load_config

    def factory(scenario):
        config = load_config(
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
        return JengaEnvironment(config=config)

    return factory


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenarios", type=Path)
    parser.add_argument("--split", choices=["train", "dev", "test"], default="dev")
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--start-seed", type=int, default=10000)
    parser.add_argument("--algorithms", nargs="+", choices=sorted(POLICY_REGISTRY), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-seconds", type=float, default=8.0)
    parser.add_argument("--settle-seconds", type=float, default=1.0)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--benchmark-version", default="1.0.0-draft")
    parser.add_argument("--formal-test", action="store_true")
    args = parser.parse_args()
    if args.formal_test and args.split != "test":
        raise ValueError("--formal-test requires --split test")

    scenarios = load_scenarios(args.scenarios) if args.scenarios else generate_scenarios(
        args.split, args.count, args.start_seed
    )
    runner = BenchmarkRunner(build_env_factory(), args.output)
    results = runner.run(
        scenarios,
        args.algorithms,
        max_seconds=args.max_seconds,
        settle_seconds=args.settle_seconds,
        limit=args.limit,
    )
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version": code_version(),
        "benchmark_version": args.benchmark_version,
        "formal_test": args.formal_test,
        "scenario_count": len(scenarios),
        "episode_count": len(results),
        "success_count": sum(result.success for result in results),
        "arguments": {key: str(value) if isinstance(value, Path) else value for key, value in vars(args).items()},
    }
    manifest_path = args.output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
