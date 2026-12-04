"""Reproduce the complete Phase-4 measurement-validity pipeline."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


def run(script: str, *args: str) -> None:
    command = [str(PYTHON), str(ROOT / "scripts" / script), *args]
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    run("phase4_graph_enumeration.py")
    run("phase4_graph_synthetic.py")
    run("phase4_contact_trace_audit.py", "--start-seed", "44001", "--count", "24", "--output", "results/phase4_contact_trace_audit.jsonl")
    run("phase4_saturated_jenga.py")
    run("phase4_saturated_sensitivity.py")
    run("phase4_practical_identifiability.py")
    run("phase4_jenga_noise_identifiability.py")
    run("phase4_friction_cone.py")
    run("phase4_common_state_extraction.py", "--start-seed", "46001", "--count", "24")
    run(
        "phase4_common_state_extraction.py",
        "--start-seed",
        "47001",
        "--count",
        "48",
        "--output",
        "results/phase4_common_state_confirmation.jsonl",
    )
    run(
        "phase4_geometric_decision.py",
        "--start-seed",
        "54001",
        "--count",
        "24",
        "--threshold",
        "0.62",
        "--output",
        "results/phase4_geometric_decision_dev.jsonl",
    )
    run(
        "phase4_geometric_decision.py",
        "--start-seed",
        "55001",
        "--count",
        "24",
        "--threshold",
        "0.62",
        "--output",
        "results/phase4_geometric_decision_test.jsonl",
    )
    run("phase4_analyze.py")
    run("phase4_plot_results.py")
    print("+", str(PYTHON), "-m pytest -q", flush=True)
    subprocess.run([str(PYTHON), "-m", "pytest", "-q"], cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
