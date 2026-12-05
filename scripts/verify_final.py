"""Verify the final manuscript freeze manifest."""

from __future__ import annotations

import hashlib
import json
import sys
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


def main() -> int:
    manifest_path = ROOT / "docs" / "final" / "freeze_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    mismatches = []
    for relative, expected in manifest["files"].items():
        path = ROOT / relative
        if not path.exists():
            mismatches.append((relative, "missing"))
            continue
        if sha256(path) != expected:
            mismatches.append((relative, "hash_mismatch"))
    for relative in manifest["phase_freezes"].values():
        if not (ROOT / relative).exists():
            mismatches.append((relative, "missing_phase_freeze"))
    print(json.dumps({"files": len(manifest["files"]), "mismatches": mismatches}, indent=2))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
