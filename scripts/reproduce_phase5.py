"""Reproduce the complete Phase-5 generalization pipeline."""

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
    run(
        "phase5_contact_generalization.py",
        "--start-seed",
        "61001",
        "--count",
        "3",
        "--output",
        "results/phase5_pilot.jsonl",
    )
    run(
        "phase5_contact_generalization.py",
        "--start-seed",
        "61004",
        "--count",
        "24",
        "--output",
        "results/phase5_contact_generalization.jsonl.gz",
    )
    run("phase5_analyze.py")
    run("phase5_plot_results.py")
    print("+", str(PYTHON), "-m pytest -q", flush=True)
    subprocess.run([str(PYTHON), "-m", "pytest", "-q"], cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
