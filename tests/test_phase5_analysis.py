from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "phase5_analysis"


def test_paired_schema_separates_extraction_and_comparison_directions():
    paired = pd.read_csv(OUTPUT / "paired_detector_gain.csv")
    assert len(paired) == 36
    assert set(paired["extraction_direction"]) == {-1, 1}
    assert set(paired["comparison_direction"]) == {"degradation", "inconclusive"}
    assert "direction" not in paired.columns


def test_online_detectors_have_no_significant_improvements():
    paired = pd.read_csv(OUTPUT / "paired_detector_gain.csv")
    assert len(paired) == 36
    assert paired["comparison_direction"].value_counts().to_dict() == {"inconclusive": 28, "degradation": 8}
    secondary = pd.read_csv(OUTPUT / "paired_neighbor_level_secondary.csv")
    assert secondary["comparison_direction"].value_counts().to_dict() == {"inconclusive": 30, "degradation": 6}


def test_confirmatory_seeds_do_not_overlap_pilot():
    pilot_path = ROOT / "results" / "phase5_pilot.jsonl"
    formal_path = ROOT / "results" / "phase5_contact_generalization.jsonl.gz"
    pilot = [json.loads(line) for line in pilot_path.read_text(encoding="utf-8").splitlines()]
    with gzip.open(formal_path, "rt", encoding="utf-8") as handle:
        formal = [json.loads(line) for line in handle]
    pilot_keys = {(row["rule"], row["target"], row["direction"], row["seed"]) for row in pilot}
    formal_keys = {(row["rule"], row["target"], row["direction"], row["seed"]) for row in formal}
    assert len(pilot) == 36
    assert len(formal) == 288
    assert pilot_keys.isdisjoint(formal_keys)


def test_speed_only_generalizes_to_all_target_direction_configs():
    summary = pd.read_csv(OUTPUT / "target_summary.csv")
    speed = summary.loc[summary["detector"] == "speed"]
    assert len(speed) == 12
    assert speed["anchor_selection_rate"].eq(1.0).all()
    assert speed.loc[speed["rule"] == "max", "coverage"].eq(1.0).all()
    assert speed["safety_rate"].eq(0.0).all()
    assert speed["collapse_rate"].eq(0.0).all()
