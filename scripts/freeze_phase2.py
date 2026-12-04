"""Freeze JengaBench Phase-2 artifacts and commit to test/OOD scenarios."""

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

from jengalab.phase2.benchmark import generate_phase2_scenarios


MASTER_SEEDS = {
    "train": 0x4A454E474150484153453252,
    "dev": 0x4A454E474150484153453344,
    "test": 0x4A454E474150484153453354,
    "ood": 0x4A454E474150484153454F4F44,
}

ARTIFACTS = (
    "docs/phase2/preregistration_v2.md",
    "docs/phase2/related_work.md",
    "docs/phase2/phase1_audit.md",
    "configs/phase2_benchmark_v2.yaml",
    "configs/phase2_default.yaml",
    "jengalab/phase2/__init__.py",
    "jengalab/phase2/actions.py",
    "jengalab/phase2/observations.py",
    "jengalab/phase2/environment.py",
    "jengalab/phase2/policies.py",
    "jengalab/phase2/benchmark.py",
    "jengalab/phase2/analysis.py",
    "scripts/run_phase2.py",
    "scripts/analyze_phase2.py",
    "scripts/phase2_microprobe_feasibility.py",
    "requirements.txt",
    "requirements-lock.txt",
    "tests/test_phase2_environment.py",
    "tests/test_phase2_policies.py",
    "tests/test_phase2_benchmark.py",
    "tests/test_phase2_analysis.py",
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


def scenario_commitment(split: str, count: int) -> dict:
    scenarios = generate_phase2_scenarios(split, count, MASTER_SEEDS[split])
    payload = json.dumps([scenario.__dict__ for scenario in scenarios], sort_keys=True)
    return {
        "split": split,
        "count": count,
        "master_seed": hex(MASTER_SEEDS[split]),
        "scenario_list_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
    }


def main() -> int:
    manifest = {
        "schema_version": 1,
        "benchmark_name": "JengaBench-Phase2",
        "benchmark_version": "2.0.0",
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "test_scenarios": scenario_commitment("test", 24),
        "ood_scenarios": scenario_commitment("ood", 12),
        "artifacts": {path: sha256_file(ROOT / path) for path in ARTIFACTS},
        "rules": {
            "formal_test_once": True,
            "no_post_test_rule_changes": True,
            "test_and_ood_not_used_for_policy_selection": True,
            "changes_require_new_version_and_full_rerun": True,
        },
    }
    output = ROOT / "docs" / "phase2" / "benchmark_freeze_v2.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
