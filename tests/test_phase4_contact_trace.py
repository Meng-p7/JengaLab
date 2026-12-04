from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def _records():
    path = ROOT / "results" / "phase4_contact_trace_audit.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_seed_44007_uses_pyramidal_l1_not_euclidean_norm():
    record = next(item for item in _records() if item["rule"] == "max" and item["seed"] == 44007)
    point = next(
        item
        for item in record["oracle"]["traces"]
        if item["observable"]["other_block"] == 52 and item["observable"]["slip_speed"] >= 1e-5
    )
    observable = point["observable"]
    expected = point["oracle"]["expected_mixed_friction"]
    assert record["metadata"]["cone_type"] == "pyramidal"
    assert observable["condim"] == 3
    assert np.isclose(observable["tangent_l1_ratio"], expected, atol=1e-12)
    assert not np.isclose(observable["tangent_norm_ratio"], expected, atol=1e-3)


def test_speed_only_pyramidal_l1_max_bounds_cover_all_recorded_targets():
    records = [item for item in _records() if item["rule"] == "max"]
    assert len(records) == 24
    assert all(item["observable"]["speed_upper_bound"] >= item["oracle"]["true_target_friction"] for item in records)
    assert all(item["observable"]["neighbor_max_max_abs_error"] < 1e-12 for item in records)


def test_speed_only_geometric_anchor_recovery_is_exact():
    records = [item for item in _records() if item["rule"] == "geometric"]
    assert len(records) == 24
    assert all(
        np.isclose(
            item["observable"]["speed_anchor_recovery"],
            item["oracle"]["true_target_friction"],
            atol=1e-12,
        )
        for item in records
    )
    assert all(item["observable"]["neighbor_max_max_abs_error"] < 1e-12 for item in records)
