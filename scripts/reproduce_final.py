"""Reproduce the complete JengaLab final manuscript package."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


def run(script: str, *args: str) -> None:
    command = [str(PYTHON), str(ROOT / "scripts" / script), *args]
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    run("phase3_two_block_mixing.py")
    run("reproduce_phase4.py")
    run("reproduce_phase5.py")
    run("reproduce_phase6.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
