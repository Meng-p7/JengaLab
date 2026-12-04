"""Run leak-free JengaBench Phase-2 active-identification experiments."""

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

from jengalab.phase2.benchmark import Phase2Runner, generate_phase2_scenarios
from jengalab.phase2.policies import PHASE2_POLICIES


MASTER_SEEDS = {
    "train": 0x4A454E474150484153453252,
    "dev": 0x4A454E474150484153453344,
    "test": 0x4A454E474150484153453354,
    "ood": 0x4A454E474150484153454F4F44,
}


def code_version() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=sorted(MASTER_SEEDS), default="dev")
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--replicate", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--algorithms", nargs="+", choices=sorted(PHASE2_POLICIES), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-actions", type=int, default=4)
    parser.add_argument("--max-extract-seconds", type=float, default=8.0)
    parser.add_argument("--safety-displacement", type=float, default=0.015)
    parser.add_argument("--probe-target-displacement", type=float, default=0.010)
    parser.add_argument("--benchmark-version", default="2.0.0-draft")
    parser.add_argument("--formal-test", action="store_true")
    args = parser.parse_args()
    if args.formal_test and args.split != "test":
        raise ValueError("--formal-test requires --split test")

    scenarios = generate_phase2_scenarios(
        args.split, args.count, MASTER_SEEDS[args.split], args.replicate
    )
    runner = Phase2Runner(args.output)
    run_kwargs = {
        "max_actions": args.max_actions,
        "max_extract_seconds": args.max_extract_seconds,
        "safety_displacement": args.safety_displacement,
        "probe_target_displacement": args.probe_target_displacement,
    }
    if args.workers > 1:
        rows = runner.run_parallel(scenarios, args.algorithms, workers=args.workers, **run_kwargs)
    else:
        rows = runner.run(scenarios, args.algorithms, **run_kwargs)
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version": code_version(),
        "benchmark_version": args.benchmark_version,
        "formal_test": args.formal_test,
        "split": args.split,
        "scenario_count": len(scenarios),
        "episode_count": len(rows),
        "success_count": sum(bool(row["success"]) for row in rows),
        "collapse_count": sum(bool(row["collapse"]) for row in rows),
        "arguments": {
            key: str(value) if isinstance(value, Path) else value
            for key, value in vars(args).items()
        },
    }
    args.output.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
