"""Freeze Phase-5 code, documentation, raw results, analyses, and figures."""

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
        "docs/phase5/*.md",
        "jengalab/phase5/*.py",
        "scripts/phase5_*.py",
        "scripts/reproduce_phase5.py",
        "scripts/freeze_phase5.py",
        "scripts/verify_phase5.py",
        "tests/test_phase5_*.py",
        "results/phase5_*.jsonl",
        "results/phase5_*.jsonl.gz",
        "results/phase5_*.json",
        "results/phase5_analysis/*.csv",
        "results/phase5_analysis_report.txt",
        "results/phase5_analysis_stdout.txt",
        "results/phase5_figures/*.png",
        "results/phase5_figures/*.svg",
        "results/phase5_history/**/*",
    ]
    files = {path for pattern in patterns for path in ROOT.glob(pattern) if path.is_file()}
    manifest = {
        "schema_version": 1,
        "phase": 5,
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "seed_commitments": {
            "pilot": [61001, 61003],
            "contact_generalization": [61004, 61027],
            "targets": [51, 52, 53],
            "directions": [-1, 1],
            "rules": ["max", "geometric"],
        },
        "files": {str(path.relative_to(ROOT)): sha256(path) for path in sorted(files)},
        "rules": {
            "historical_test_not_used_for_tuning": True,
            "no_post_freeze_rule_changes": True,
            "phase4_freeze_preserved": True,
        },
    }
    output = ROOT / "docs" / "phase5" / "freeze_manifest.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"files": len(files), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
