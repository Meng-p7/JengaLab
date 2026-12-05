"""Freeze Phase-6 code, documentation, raw results, analyses, and figures."""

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
        "docs/phase6/*.md",
        "jengalab/phase6/*.py",
        "scripts/phase6_*.py",
        "scripts/reproduce_phase6.py",
        "scripts/freeze_phase6.py",
        "scripts/verify_phase6.py",
        "tests/test_phase6_*.py",
        "results/phase6_*.jsonl.gz",
        "results/phase6_noise/*.csv",
        "results/phase6_noise/*.csv.gz",
        "results/phase6_analysis/*.csv",
        "results/phase6_analysis_report.txt",
        "results/phase6_analysis_stdout.txt",
        "results/phase6_figures/*.png",
        "results/phase6_figures/*.svg",
        "results/phase6_history/**/*",
    ]
    files = {path for pattern in patterns for path in ROOT.glob(pattern) if path.is_file()}
    manifest = {
        "schema_version": 1,
        "phase": 6,
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "seed_commitments": {
            "dev": [61004, 61015],
            "confirmatory": [62001, 62024],
            "noise_seed_base": 63001,
            "force_noise_cv": [0.0, 0.01, 0.05, 0.10],
            "contact_dropout": [0.0, 0.05, 0.10],
            "replicates": 50,
        },
        "files": {str(path.relative_to(ROOT)): sha256(path) for path in sorted(files)},
        "rules": {
            "historical_test_not_used_for_tuning": True,
            "no_post_freeze_rule_changes": True,
            "phase4_phase5_freezes_preserved": True,
        },
    }
    output = ROOT / "docs" / "phase6" / "freeze_manifest.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"files": len(files), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
