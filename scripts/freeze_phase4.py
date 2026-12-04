"""Freeze all Phase-4 code, documentation, raw results, and analyses."""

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


TEXT_SUFFIXES = {".md", ".py", ".json", ".jsonl", ".csv", ".txt", ".log", ".bib", ".svg"}


def sha256(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def code_version() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    patterns = [
        "docs/phase4/*.md",
        "docs/phase4/*.bib",
        "jengalab/phase4/*.py",
        "scripts/phase4_*.py",
        "scripts/reproduce_phase4.py",
        "scripts/freeze_phase4.py",
        "scripts/verify_phase4.py",
        "tests/test_phase4_*.py",
        "results/phase4_*.jsonl",
        "results/phase4_*.json",
        "results/phase4_analysis/*.csv",
        "results/phase4_analysis_report.txt",
        "results/phase4_practical_identifiability/*.csv",
        "results/phase4_practical_identifiability_report.txt",
        "results/phase4_jenga_noise_identifiability/*.csv",
        "results/phase4_*_report.txt",
        "results/phase4_*.log",
        "results/phase4_figures/*.png",
        "results/phase4_figures/*.svg",
    ]
    files = set()
    for pattern in patterns:
        files.update(path for path in ROOT.glob(pattern) if path.is_file())
    manifest = {
        "schema_version": 1,
        "phase": 4,
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "seed_commitments": {
            "graph_synthetic": [45001, 45003],
            "jenga_saturated": [44001, 44024],
            "common_state_pilot": [46001, 46024],
            "common_state_confirmation": [47001, 47048],
            "saturated_sensitivity": [48001, 48006],
            "geometric_decision_dev": [54001, 54024],
            "geometric_decision_test": [55001, 55024],
            "friction_cone": [51001, 51003],
            "practical_identifiability": [52001, 52200],
            "jenga_noise": [53001, 53001],
        },
        "files": {str(path.relative_to(ROOT)): sha256(path) for path in sorted(files)},
        "rules": {
            "historical_test_not_used_for_tuning": True,
            "no_post_freeze_rule_changes": True,
            "v1_v2_phase3_freezes_preserved": True,
        },
    }
    output = ROOT / "docs" / "phase4" / "freeze_manifest.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"files": len(files), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
