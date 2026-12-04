"""Freeze Phase-3 identifiability artifacts and record seed commitments."""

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


ARTIFACTS = (
    "docs/phase3/preregistration.md",
    "docs/phase3/technical_note.md",
    "docs/phase3/results_report.md",
    "docs/phase3/paper_draft.md",
    "docs/phase3/evidence_review.md",
    "docs/phase3/candidate_directions.md",
    "docs/phase3/README.md",
    "jengalab/phase3/__init__.py",
    "jengalab/phase3/inference.py",
    "scripts/phase3_two_block_mixing.py",
    "scripts/phase3_jenga_mixing.py",
    "scripts/phase3_analyze_inference.py",
    "scripts/phase3_mixing_extraction_effect.py",
    "scripts/phase3_plot_results.py",
    "scripts/phase3_probe_risk_audit.py",
    "scripts/phase3_identifiability_pilot.py",
    "scripts/phase3_slip_observable_pilot.py",
    "tests/test_phase3_inference.py",
)

RESULT_PATTERNS = (
    "results/phase3_two_block_mixing.jsonl",
    "results/phase3_jenga_mixing.jsonl",
    "results/phase3_jenga_mixing_confirmation.jsonl",
    "results/phase3_mixing_extraction_effect.jsonl",
    "results/phase3_mixing_extraction_confirmation.jsonl",
    "results/phase3_inference_confirmation_analysis/summary.csv",
    "results/phase3_paired_inference_results.jsonl",
    "results/phase3_mixing_extraction_paired.jsonl",
    "results/phase3_effective_friction_audit.jsonl",
    "results/phase3_probe_risk_audit.jsonl",
    "results/phase3_posterior_target_audit.jsonl",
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
    artifacts = {path: sha256_file(ROOT / path) for path in ARTIFACTS}
    results = {path: sha256_file(ROOT / path) for path in RESULT_PATTERNS}
    manifest = {
        "schema_version": 1,
        "phase": 3,
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "seed_commitments": {
            "two_block": [34001, 34002, 34003],
            "jenga_dev": [35001, 35006],
            "jenga_pilot_test": [35007, 35012],
            "jenga_confirmation": [36001, 36024],
            "extraction_pilot": [37001, 37012],
            "extraction_confirmation": [38001, 38024],
        },
        "artifacts": artifacts,
        "results": results,
        "rules": {
            "historical_test_not_used_for_tuning": True,
            "no_post_freeze_rule_changes": True,
            "v1_v2_freezes_preserved": True,
        },
    }
    output = ROOT / "docs" / "phase3" / "freeze_manifest.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
