from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def _records():
    path = ROOT / "results" / "phase4_friction_cone.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_pyramidal_cone_uses_l1_boundary_in_all_snapshots():
    records = [record for record in _records() if record["cone"] == "pyramidal"]
    assert len(records) == 9
    for record in records:
        for stage in ("at_1mm", "sustained_10mm"):
            snapshot = record[stage]
            assert snapshot["condim"] == 3
            assert np.isclose(snapshot["tangent_l1_ratio"], 0.5, atol=1e-10)


def test_elliptic_control_uses_l2_boundary_in_all_snapshots():
    records = [record for record in _records() if record["cone"] == "elliptic"]
    assert len(records) == 9
    for record in records:
        for stage in ("at_1mm", "sustained_10mm"):
            snapshot = record[stage]
            assert snapshot["condim"] == 3
            assert np.isclose(snapshot["tangent_norm_ratio"], 0.5, atol=1e-10)


def test_rotated_pyramidal_norm_is_not_the_boundary_scalar():
    record = next(
        record
        for record in _records()
        if record["cone"] == "pyramidal" and record["angle_deg"] == 45.0
    )
    snapshot = record["at_1mm"]
    assert np.isclose(snapshot["tangent_l1_ratio"], 0.5, atol=1e-10)
    assert snapshot["tangent_norm_ratio"] < 0.45
    assert snapshot["tangent_max_component_ratio"] < 0.35
