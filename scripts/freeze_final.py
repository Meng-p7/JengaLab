"""Freeze the final manuscript package and record phase-freeze references."""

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

TEXT_SUFFIXES = {".md", ".py", ".json", ".bib"}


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
        "docs/final/*.md",
        "docs/final/*.bib",
        "docs/final/*.pdf",
        "docs/final/freeze_manifest.json",
        "requirements-pdf.txt",
        "scripts/render_final_pdf.py",
        "scripts/reproduce_final.py",
        "scripts/freeze_final.py",
        "scripts/verify_final.py",
        "docs/phase3/freeze_manifest.json",
        "docs/phase4/freeze_manifest.json",
        "docs/phase5/freeze_manifest.json",
        "docs/phase6/freeze_manifest.json",
    ]
    files = {path for pattern in patterns for path in ROOT.glob(pattern) if path.is_file() and path.name != "freeze_manifest.json"}
    manifest = {
        "schema_version": 1,
        "phase": "final",
        "status": "frozen",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_at_freeze": code_version(),
        "files": {str(path.relative_to(ROOT)): sha256(path) for path in sorted(files)},
        "phase_freezes": {
            "phase3": "docs/phase3/freeze_manifest.json",
            "phase4": "docs/phase4/freeze_manifest.json",
            "phase5": "docs/phase5/freeze_manifest.json",
            "phase6": "docs/phase6/freeze_manifest.json",
        },
        "rules": {
            "no_post_freeze_rule_changes": True,
            "historical_freezes_preserved": True,
        },
    }
    output = ROOT / "docs" / "final" / "freeze_manifest.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"files": len(files), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
