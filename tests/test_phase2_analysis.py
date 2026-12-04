from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from jengalab.phase2.analysis import (
    Phase2AnalysisError,
    _wilson,
    compare_to_baseline,
    holm_adjust,
    load_results,
    summarize,
)


def frame() -> pd.DataFrame:
    rows = []
    for index in range(12):
        for algorithm, success, collapse in (
            ("base", index < 6, index < 6),
            ("active", index < 5, index < 1),
        ):
            rows.append(
                {
                    "scenario_id": f"s{index}",
                    "algorithm": algorithm,
                    "success": success,
                    "safety_violation": not success,
                    "structural_collapse": collapse,
                    "probe_count": 0 if algorithm == "base" else 2,
                    "wall_time": 5.0 + index * 0.1,
                }
            )
    return pd.DataFrame(rows)


def test_wilson_interval_is_not_degenerate_at_zero():
    low, high = _wilson(0, 12)
    assert low == pytest.approx(0.0, abs=1e-12)
    assert 0.2 < high < 0.4
    low_one, high_one = _wilson(12, 12)
    assert 0.7 < low_one < 1.0
    assert high_one == 1.0


def test_summary_uses_wilson_and_preserves_counts():
    summary = summarize(frame()).set_index("algorithm")
    assert summary.loc["base", "success_count"] == 6
    assert summary.loc["base", "success_ci_low"] > 0.0
    assert summary.loc["active", "structural_collapse_count"] == 1


def test_holm_adjustment_is_monotone_and_bounded():
    adjusted = holm_adjust([0.01, 0.04, 0.03])
    np.testing.assert_allclose(adjusted, [0.03, 0.06, 0.06])
    assert np.all((adjusted >= 0) & (adjusted <= 1))


def test_paired_comparison_reports_effect_and_holm_status():
    result = compare_to_baseline(frame(), "base", metrics=["success", "structural_collapse"])
    active = result.loc[result["algorithm"] == "active"].set_index("metric")
    assert active.loc["success", "n_pairs"] == 12
    assert active.loc["success", "mean_difference"] == pytest.approx(-1 / 12)
    assert active.loc["structural_collapse", "mean_difference"] == pytest.approx(-5 / 12)
    assert "p_holm" in active.columns


def test_loader_rejects_duplicates(tmp_path):
    path = tmp_path / "results.jsonl"
    data = frame()
    data.to_json(path, orient="records", lines=True)
    assert len(load_results(path)) == 24
    duplicate = pd.concat([data, data.iloc[[0]]], ignore_index=True)
    duplicate.to_json(path, orient="records", lines=True)
    with pytest.raises(Phase2AnalysisError, match="Duplicate"):
        load_results(path)
