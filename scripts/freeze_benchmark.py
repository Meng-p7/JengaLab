"""Freeze JengaBench v1 artifacts and commit to the independent test scenarios.

This script does not run policies. It hashes the benchmark definition, code,
configuration, dependencies, and the deterministic test-scenario list.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.benchmark import generate_scenarios


ARTIFACTS = (
    "docs/benchmark_spec_v1.md",
    "configs/benchmark_v1.yaml",
    "configs/physics_default.yaml",
    "jengalab/__init__.py",
    "jengalab/simulation.py",
    "jengalab/benchmark.py",
    "jengalab/policies.py",
    "jengalab/analysis.py",
    "scripts/run_benchmark.py",
    "scripts/analyze_results.py",
    "scripts/validate_physics.py",
    "scripts/sweep_safety_gate.py",
    "requirements.txt",
    "requirements-lock.txt",
    "tests/test_simulation.py",
    "tests/test_benchmark.py",
    "tests/test_analysis.py",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_version() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    scenarios = generate_scenarios("test", 12, 20000)
    scenario_payload = json.dumps([scenario.__dict__ for scenario in scenarios], sort_keys=True)
    scenario_hash = hashlib.sha256(scenario_payload.encode("utf-8")).hexdigest()
    manifest = {
        "schema_version": 1,
        "benchmark_name": "JengaBench",
        "benchmark_version": "1.0.0",
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "test_scenarios": {
            "split": "test",
            "count": len(scenarios),
            "start_seed": 20000,
            "scenario_list_sha256": scenario_hash,
            "note": "The scenario list is deterministic from the frozen generator and seed range.",
        },
        "artifacts": {path: sha256_file(ROOT / path) for path in ARTIFACTS},
        "rules": {
            "formal_test_once": True,
            "no_post_test_rule_changes": True,
            "test_not_used_for_policy_selection": True,
            "changes_require_new_version_and_full_rerun": True,
        },
    }
    output = ROOT / "docs" / "benchmark_freeze_v1.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
