"""Derive the small figure-source tables from the frozen ``results/`` artifacts.

This script is **read-only with respect to every protected path**.  It opens
files under ``results/`` in read mode, extracts the subsets the manuscript
figures need, and writes only into ``docs/final/figures/data/``.

Nothing here recomputes, filters, smooths or rescales a result.  Every value
written out is copied verbatim from a frozen artifact, so a figure can never
disagree with the analysis table it came from.

Run::

    .\\.venv\\Scripts\\python.exe docs/final/figures/src/extract_figure_data.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
DATA_DIR = SRC_DIR.parent / "data"
REPO_ROOT = SRC_DIR.parents[3]

PHASE4_TRACE = REPO_ROOT / "results" / "phase4_contact_trace_audit.jsonl"


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def load_phase4_records() -> list[dict]:
    records: list[dict] = []
    with PHASE4_TRACE.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def group_contacts(record: dict) -> dict[tuple[int, int], list[dict]]:
    """Group a probe's trace points by ``(other_block, contact_id)``."""
    groups: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for point in record["oracle"]["traces"]:
        observable = point["observable"]
        groups[(int(observable["other_block"]), int(observable["contact_id"]))].append(point)
    for series in groups.values():
        series.sort(key=lambda item: item["observable"]["time_s"])
    return groups


def extract_probe_actions(records: list[dict]) -> Path:
    """Action metadata for the Figure 2 probe-ramp panel."""
    rows = []
    for record in records:
        action = record["metadata"]["action"]
        probe = record["observable"]["probe"]
        rows.append(
            {
                "seed": record["seed"],
                "rule": record["rule"],
                "target_block": action["block_id"],
                "direction": action["direction"],
                "peak_force_n": action["peak_force_n"],
                "nominal_duration_s": action["duration_s"],
                "timestep_s": record["metadata"]["timestep_s"],
                "condim": record["metadata"]["condim"],
                "cone_type": record["metadata"]["cone_type"],
                "realised_duration_s": probe["duration_s"],
                "max_target_displacement_m": probe["max_target_displacement_m"],
                "max_non_target_displacement_m": probe["max_non_target_displacement_m"],
                "n_trace_points": probe["n_trace_points"],
                "target_limit_reached": probe["target_limit_reached"],
                "non_target_safety_violation": probe["non_target_safety_violation"],
                "structural_collapse": probe["structural_collapse"],
            }
        )
    return write_csv(DATA_DIR / "fig02_probe_actions.csv", list(rows[0].keys()), rows)


def _series_rows(record: dict, key: tuple[int, int], series: list[dict], tag: str) -> list[dict]:
    rows = []
    for point in series:
        observable = point["observable"]
        oracle = point["oracle"]
        rows.append(
            {
                "tag": tag,
                "seed": record["seed"],
                "rule": record["rule"],
                "target_block": record["metadata"]["action"]["block_id"],
                "other_block": observable["other_block"],
                "contact_id": observable["contact_id"],
                "time_s": observable["time_s"],
                "normal_force_n": observable["normal_force"],
                "tangent_1_n": observable["tangent_1"],
                "tangent_2_n": observable["tangent_2"],
                "tangent_l1_ratio": observable["tangent_l1_ratio"],
                "tangent_norm_ratio": observable["tangent_norm_ratio"],
                "tangent_max_component_ratio": observable["tangent_max_component_ratio"],
                "slip_speed_mps": observable["slip_speed"],
                "expected_mixed_friction": oracle["expected_mixed_friction"],
                "other_true_friction": oracle["other_true_friction"],
                "cone_type": observable["cone_type"],
            }
        )
    return rows


def extract_mechanism_traces(records: list[dict]) -> Path:
    """Real contact time series for Figures 3c, 5a and 5b.

    Selection rule (declared, not tuned):

    * ``saturated`` -- the contact in seed 44001 / ``max`` with the most trace
      points whose maximum pyramidal L1 ratio reaches the theoretical mixed
      friction to within 1e-12.
    * ``stick`` -- the contact in the same probe with the most trace points
      whose maximum pyramidal L1 ratio stays strictly below 98 % of the
      theoretical mixed friction, i.e. a contact that never reaches the cone
      boundary.
    """
    record = next(r for r in records if r["seed"] == 44001 and r["rule"] == "max")
    groups = group_contacts(record)

    saturated_key = None
    saturated_len = -1
    stick_key = None
    stick_len = -1
    for key, series in groups.items():
        expected = series[0]["oracle"]["expected_mixed_friction"]
        peak = max(point["observable"]["tangent_l1_ratio"] for point in series)
        if abs(peak - expected) <= 1e-12 and len(series) > saturated_len:
            saturated_key, saturated_len = key, len(series)
        if peak < 0.98 * expected and len(series) > stick_len:
            stick_key, stick_len = key, len(series)

    if saturated_key is None or stick_key is None:
        raise RuntimeError("could not locate the declared saturated/stick contacts")

    rows: list[dict] = []
    rows.extend(_series_rows(record, saturated_key, groups[saturated_key], "saturated"))
    rows.extend(_series_rows(record, stick_key, groups[stick_key], "stick"))
    return write_csv(DATA_DIR / "fig03_fig05_contact_traces.csv", list(rows[0].keys()), rows)


def extract_seed44007_counterexample(records: list[dict]) -> Path:
    """The recorded seed-44007 contact quoted in manuscript section 5.3."""
    record = next(r for r in records if r["seed"] == 44007 and r["rule"] == "max")
    groups = group_contacts(record)
    rows: list[dict] = []
    for key, series in groups.items():
        if key[0] != 52:
            continue
        rows.extend(_series_rows(record, key, series, "seed44007_block52"))
    if not rows:
        raise RuntimeError("seed 44007 has no contact with block 52")
    return write_csv(DATA_DIR / "fig09_seed44007_contact.csv", list(rows[0].keys()), rows)


def extract_contact_census(records: list[dict]) -> Path:
    """Per-probe census of contacts that do and do not reach the cone boundary.

    Supports the manuscript statement that not every recorded contact reaches
    the boundary, which is the mechanism behind the stick / low-demand regime.
    """
    rows = []
    for record in records:
        groups = group_contacts(record)
        reached = 0
        unreached = 0
        for series in groups.values():
            expected = series[0]["oracle"]["expected_mixed_friction"]
            peak = max(point["observable"]["tangent_l1_ratio"] for point in series)
            if abs(peak - expected) <= 1e-9:
                reached += 1
            else:
                unreached += 1
        rows.append(
            {
                "seed": record["seed"],
                "rule": record["rule"],
                "n_contacts": len(groups),
                "n_reaching_boundary": reached,
                "n_below_boundary": unreached,
                "n_selected_neighbors": record["observable"]["n_selected_neighbors"],
                "neighbor_max_mae": record["observable"]["neighbor_max_mae"],
                "speed_upper_bound": record["observable"]["speed_upper_bound"],
                "true_target_friction": record["oracle"]["true_target_friction"],
            }
        )
    return write_csv(DATA_DIR / "fig05_contact_census.csv", list(rows[0].keys()), rows)


def main() -> int:
    if not PHASE4_TRACE.exists():
        print(f"missing frozen artifact: {PHASE4_TRACE}", file=sys.stderr)
        return 1
    records = load_phase4_records()
    written = [
        extract_probe_actions(records),
        extract_mechanism_traces(records),
        extract_seed44007_counterexample(records),
        extract_contact_census(records),
    ]
    for path in written:
        print(path.relative_to(REPO_ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
