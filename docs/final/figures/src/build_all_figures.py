"""Build every manuscript figure.

Runs the read-only data extraction first, then each figure script, and prints
the files written.  Nothing outside ``docs/final/figures/`` is touched.

Run::

    .\\.venv\\Scripts\\python.exe docs/final/figures/src/build_all_figures.py
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

MODULES = [
    "extract_figure_data",
    "fig01_measurement_framework",
    "fig02_contact_mechanism",
    "fig03_measurement_regimes",
    "fig04_simulation_environment",
    "fig05_measurement_pipeline",
    "fig06_mixing_task_safety",
    "fig07_graph_identifiability",
    "fig08_practical_identifiability",
    "fig09_cone_scalar",
    "fig10_phase5_generalization_dropout",
    "fig11_phase6_noise_coverage",
    "fig12_decision_relevance",
]


def main() -> int:
    failures: list[str] = []
    for name in MODULES:
        try:
            module = importlib.import_module(name)
        except Exception as error:  # noqa: BLE001 - report and continue
            failures.append(f"{name}: import failed: {error}")
            continue
        if name == "extract_figure_data":
            module.main()
            continue
        try:
            written = module.build()
        except Exception as error:  # noqa: BLE001 - report and continue
            failures.append(f"{name}: build failed: {error}")
            continue
        for path in written:
            print(f"  {path.name}")
        print(f"{name}: {len(written)} files")

    if failures:
        print("\nFAILURES")
        for line in failures:
            print(f"  {line}")
        return 1
    print(f"\nall {len(MODULES) - 1} figures built")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
