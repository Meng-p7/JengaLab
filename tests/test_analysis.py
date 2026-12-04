"""Synthetic-data tests for experiment analysis utilities."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from jengalab.analysis import (
    AnalysisError,
    bootstrap_ci,
    failure_reason_counts,
    grouped_summaries,
    load_results,
    paired_bootstrap_ci,
    paired_comparisons,
    plot_results,
    validate_results,
)


@pytest.fixture
def episodes() -> pd.DataFrame:
    rows = []
    for index in range(12):
        for algorithm in ("static", "adaptive"):
            success = index < (4 if algorithm == "static" else 9)
            rows.append(
                {
                    "scenario_id": f"scenario-{index:02d}",
                    "seed": index,
                    "algorithm": algorithm,
                    "success": success,
                    "collapse": not success and index % 3 == 0,
                    "target_extracted": 5 if success else index % 5,
                    "non_target_max_displacement": 0.01 + index * 0.001
                    + (0.02 if algorithm == "static" else 0.0),
                    "tower_height_loss": 0.001 * index
                    + (0.01 if algorithm == "static" else 0.0),
                    "max_tilt": 0.02 + index * 0.002,
                    "extraction_time": 2.0 + index * 0.1,
                    "sim_time": 3.0 + index * 0.2,
                    "wall_time": 0.2 + index * 0.03
                    + (0.1 if algorithm == "static" else 0.0),
                    "failure_reason": None
                    if success
                    else ("collapse" if index % 3 == 0 else "blocked"),
                    "metadata_tag": f"group-{index % 2}",
                }
            )
    return pd.DataFrame(rows)


def test_validate_normalizes_without_mutating_and_preserves_metadata(episodes):
    original = episodes.copy(deep=True)
    validated = validate_results(episodes)

    pd.testing.assert_frame_equal(episodes, original)
    assert validated["seed"].tolist() == [str(index) for index in range(12) for _ in range(2)]
    assert validated["metadata_tag"].equals(episodes["metadata_tag"])
    assert validated["success"].dtype == "boolean"
    assert not validated.duplicated(["scenario_id", "seed", "algorithm"]).any()


def test_validate_accepts_csv_boolean_spellings_and_integer_seed_strings():
    frame = pd.DataFrame(
        [
            {"scenario_id": "s1", "seed": "007", "algorithm": "a", "success": "true"},
            {"scenario_id": "s2", "seed": 8.0, "algorithm": "a", "success": "0"},
        ]
    )
    validated = validate_results(frame)
    assert validated["seed"].tolist() == ["7", "8"]
    assert validated["success"].tolist() == [True, False]


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [
        ("success", "maybe", "boolean"),
        ("seed", 1.5, "integer"),
        ("wall_time", -1, "negative"),
        ("non_target_max_displacement", np.inf, "finite"),
        ("target_extracted", 1.5, "integer-valued"),
        ("failure_reason", 42, "strings"),
    ],
)
def test_validate_rejects_invalid_values(episodes, column, value, message):
    invalid = episodes.copy()
    invalid[column] = invalid[column].astype(object)
    invalid.loc[0, column] = value
    with pytest.raises(AnalysisError, match=message):
        validate_results(invalid)


def test_validate_allows_signed_final_clearance_but_rejects_negative_displacement(episodes):
    episodes.loc[0, "target_clearance"] = -0.01
    episodes.loc[0, "final_target_clearance"] = -0.02
    validated = validate_results(episodes)
    assert validated.loc[0, "target_clearance"] == -0.01
    assert validated.loc[0, "final_target_clearance"] == -0.02

    episodes.loc[0, "non_target_max_displacement"] = -0.01
    with pytest.raises(AnalysisError, match="negative"):
        validate_results(episodes)


def test_validate_rejects_missing_required_columns_and_duplicate_episodes(episodes):
    with pytest.raises(AnalysisError, match="Missing required columns"):
        validate_results(episodes.drop(columns="scenario_id"))
    duplicate = pd.concat([episodes, episodes.iloc[[0]]], ignore_index=True)
    with pytest.raises(AnalysisError, match="Duplicate"):
        validate_results(duplicate)
    with pytest.raises(AnalysisError, match="no episodes"):
        validate_results(episodes.iloc[:0])


def test_load_results_jsonl_and_csv_round_trip(episodes, tmp_path):
    jsonl_path = tmp_path / "episodes.jsonl"
    csv_path = tmp_path / "episodes.csv"
    episodes.to_json(jsonl_path, orient="records", lines=True)
    episodes.to_csv(csv_path, index=False)

    from_jsonl = load_results(jsonl_path)
    from_csv = load_results(csv_path)
    pd.testing.assert_frame_equal(from_jsonl, from_csv)
    assert len(from_jsonl) == len(episodes)


def test_load_results_reports_bad_json_and_unknown_extension(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text('{"scenario_id": "s1"}\nnot json\n', encoding="utf-8")
    with pytest.raises(AnalysisError, match="line 2"):
        load_results(path)
    with pytest.raises(AnalysisError, match="extension"):
        load_results(tmp_path / "episodes.txt")


def test_bootstrap_ci_is_reproducible_bounded_and_flags_small_samples():
    values = [0, 1, 0, 1, 1, 0, 1, 1, 0, 1]
    first = bootstrap_ci(values, n_bootstrap=500, random_state=7)
    second = bootstrap_ci(values, n_bootstrap=500, random_state=7)
    assert first == second
    assert first["estimate"] == pytest.approx(0.6)
    assert 0 <= first["ci_low"] <= first["estimate"] <= first["ci_high"] <= 1
    assert first["reliable"] is True
    assert bootstrap_ci([1], n_bootstrap=50)["reliable"] is False
    assert bootstrap_ci([], n_bootstrap=50)["estimate"] is None
    with pytest.raises(AnalysisError, match="confidence"):
        bootstrap_ci(values, confidence=1.0)


def test_bootstrap_chunking_matches_single_pass_random_stream():
    values = np.linspace(-1.0, 1.0, 101)
    n_bootstrap = 10_000
    result = bootstrap_ci(values, n_bootstrap=n_bootstrap, random_state=13)
    rng = np.random.default_rng(13)
    indices = rng.integers(0, values.size, size=(n_bootstrap, values.size))
    means = values[indices].mean(axis=1)
    expected_low, expected_high = np.quantile(means, [0.025, 0.975])
    assert result["ci_low"] == pytest.approx(expected_low)
    assert result["ci_high"] == pytest.approx(expected_high)


def test_grouped_summaries_counts_metrics_and_missing_values(episodes):
    episodes.loc[0, "wall_time"] = np.nan
    summary = grouped_summaries(
        episodes, group_by=["algorithm"], n_bootstrap=200, random_state=3
    ).set_index("algorithm")
    static = summary.loc["static"]
    adaptive = summary.loc["adaptive"]
    assert static["n_episodes"] == 12
    assert static["n_successes"] == 4
    assert static["success_rate"] == pytest.approx(4 / 12)
    assert adaptive["success_rate"] == pytest.approx(9 / 12)
    assert static["wall_time_n"] == 11
    assert adaptive["wall_time_n"] == 12
    assert static["success_ci_low"] <= static["success_rate"] <= static["success_ci_high"]
    assert static["target_extracted_mean"] == pytest.approx(
        episodes.loc[episodes["algorithm"] == "static", "target_extracted"].mean()
    )


def test_failure_reason_counts_reconcile_and_include_missing(episodes):
    episodes.loc[(episodes["algorithm"] == "static") & ~episodes["success"], "failure_reason"] = None
    counts = failure_reason_counts(episodes)
    static = counts.loc[counts["algorithm"] == "static"]
    adaptive = counts.loc[counts["algorithm"] == "adaptive"]
    assert static["count"].sum() == 8
    assert static["n_failures"].eq(8).all()
    assert static["fraction_of_failures"].sum() == pytest.approx(1.0)
    assert set(static["failure_reason"]) == {"(missing)"}
    assert set(adaptive["failure_reason"]) == {"collapse", "blocked"}


def test_paired_comparison_uses_only_shared_ids_and_complete_values(episodes):
    extra = episodes.iloc[[0]].copy()
    extra["algorithm"] = "adaptive"
    extra["scenario_id"] = "adaptive-only"
    episodes = pd.concat([episodes, extra], ignore_index=True)
    episodes.loc[
        (episodes["algorithm"] == "adaptive") & (episodes["scenario_id"] == "scenario-00"),
        "tower_height_loss",
    ] = np.nan

    result = paired_comparisons(
        episodes, baseline="static", metrics="tower_height_loss", n_bootstrap=300
    ).iloc[0]
    assert result["n_pairs"] == 11
    assert result["test"] == "wilcoxon_signed_rank"
    assert result["p_value_type"] == "scipy_auto"
    assert result["tower_height_loss_baseline_mean"] == pytest.approx(0.016)
    assert result["tower_height_loss_candidate_mean"] == pytest.approx(0.006)
    assert result["mean_difference"] == pytest.approx(-0.01)
    assert "unadjusted" in result["caveats"].lower()


def test_exact_paired_permutation_and_underpowered_status():
    rows = []
    for index in range(4):
        for algorithm, success in (("base", False), ("better", True)):
            rows.append(
                {
                    "scenario_id": f"s{index}",
                    "seed": index,
                    "algorithm": algorithm,
                    "success": success,
                }
            )
    result = paired_comparisons(pd.DataFrame(rows), "base", n_bootstrap=100).iloc[0]
    assert result["n_pairs"] == 4
    assert result["p_value"] == pytest.approx(0.125)
    assert result["status"] == "underpowered"
    assert result["ci_low"] == result["ci_high"] == 1.0


def test_paired_wilcoxon_for_continuous_metric(episodes):
    result = paired_comparisons(
        episodes, baseline="static", metrics="tower_height_loss", n_bootstrap=300
    ).iloc[0]
    assert result["test"] == "wilcoxon_signed_rank"
    assert result["n_pairs"] == 12
    assert result["mean_difference"] == pytest.approx(-0.01)
    assert result["p_value"] < 0.05
    assert result["status"] == "nominal_signal"
    assert "symmetric" in result["caveats"].lower()


def test_paired_comparison_handles_no_overlap_and_zero_differences():
    rows = []
    for index in range(10):
        for algorithm, scenario in (("base", f"b{index}"), ("other", f"o{index}")):
            rows.append(
                {
                    "scenario_id": scenario,
                    "seed": index,
                    "algorithm": algorithm,
                    "success": True,
                    "sim_time": 1.0,
                }
            )
    frame = pd.DataFrame(rows)
    result = paired_comparisons(frame, "base", metrics=["success", "sim_time"]).iloc[0]
    assert result["n_pairs"] == 0
    assert result["status"] == "not_testable"
    assert result["p_value"] is None
    assert pd.isna(result["mean_difference"])

    rows = []
    for index in range(10):
        for algorithm in ("base", "other"):
            rows.append(
                {
                    "scenario_id": f"s{index}",
                    "seed": index,
                    "algorithm": algorithm,
                    "success": True,
                    "sim_time": 2.0,
                }
            )
    zero = paired_comparisons(pd.DataFrame(rows), "base", metrics="sim_time").iloc[0]
    assert zero["p_value"] == 1.0
    assert zero["p_value_type"] == "all_differences_zero"


def test_monte_carlo_permutation_path_for_more_than_sixteen_pairs():
    rows = []
    for index in range(17):
        for algorithm, success in (("base", False), ("better", True)):
            rows.append(
                {
                    "scenario_id": f"s{index}",
                    "seed": index,
                    "algorithm": algorithm,
                    "success": success,
                }
            )
    result = paired_comparisons(
        pd.DataFrame(rows), "base", n_bootstrap=100, random_state=11
    ).iloc[0]
    assert result["p_value_type"] == "monte_carlo_sign_flip"
    assert result["p_value"] < 0.01
    assert result["status"] == "nominal_signal"


def test_paired_bootstrap_ci_resamples_differences_together():
    result = paired_bootstrap_ci([1, -1, 1, 1], n_bootstrap=300, random_state=2)
    assert result["estimate"] == pytest.approx(0.5)
    assert result["n"] == 4
    assert result["reliable"] is False
    assert result["ci_low"] <= result["estimate"] <= result["ci_high"]


def test_plots_create_valid_png_and_svg(episodes, tmp_path):
    paths = plot_results(episodes, tmp_path, n_bootstrap=100)
    names = {path.name for path in paths}
    assert names == {
        "success_rates.png",
        "success_rates.svg",
        "outcome_distributions.png",
        "outcome_distributions.svg",
        "runtime_scaling.png",
        "runtime_scaling.svg",
    }
    for path in paths:
        assert path.stat().st_size > 100
        if path.suffix == ".png":
            assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        else:
            assert "<svg" in path.read_text(encoding="utf-8")


def test_plots_skip_unavailable_optional_metrics(tmp_path):
    frame = pd.DataFrame(
        [
            {"scenario_id": "s1", "seed": 1, "algorithm": "a", "success": True},
            {"scenario_id": "s2", "seed": 2, "algorithm": "a", "success": False},
        ]
    )
    paths = plot_results(frame, tmp_path, n_bootstrap=50, formats=["png"])
    assert [path.name for path in paths] == ["success_rates.png"]


def _run_cli(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", "scripts/analyze_results.py", *arguments],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_produces_summary_csv_figures_and_valid_json(episodes, tmp_path):
    input_path = tmp_path / "episodes.jsonl"
    output_dir = tmp_path / "analysis"
    episodes.to_json(input_path, orient="records", lines=True)
    completed = _run_cli(
        "--input",
        str(input_path),
        "--output-dir",
        str(output_dir),
        "--baseline",
        "static",
        "--metric",
        "success",
        "--metric",
        "tower_height_loss",
        "--bootstrap",
        "200",
        "--seed",
        "5",
    )
    assert completed.returncode == 0, completed.stderr
    assert (output_dir / "grouped_summary.csv").is_file()
    assert (output_dir / "failure_reason_counts.csv").is_file()
    assert (output_dir / "paired_comparisons.csv").is_file()
    assert len(list(output_dir.glob("*.png"))) == 3
    assert len(list(output_dir.glob("*.svg"))) == 3

    payload = json.loads((output_dir / "summary.json").read_text(encoding="utf-8"))
    assert payload["n_episodes"] == 24
    assert payload["n_algorithms"] == 2
    assert payload["parameters"]["baseline"] == "static"
    assert len(payload["paired_comparisons"]) == 2
    assert len(payload["figures"]) == 6
    assert all(caveat for caveat in payload["caveats"])


def test_cli_no_plots_and_invalid_input(episodes, tmp_path):
    input_path = tmp_path / "episodes.csv"
    output_dir = tmp_path / "tables"
    episodes.to_csv(input_path, index=False)
    completed = _run_cli(
        "--input", str(input_path), "--output-dir", str(output_dir), "--no-plots"
    )
    assert completed.returncode == 0, completed.stderr
    assert not list(output_dir.glob("*.png"))
    payload = json.loads((output_dir / "summary.json").read_text(encoding="utf-8"))
    assert payload["paired_comparisons"] is None

    invalid_path = tmp_path / "invalid.csv"
    episodes.drop(columns="success").to_csv(invalid_path, index=False)
    failed = _run_cli("--input", str(invalid_path), "--output-dir", str(tmp_path / "bad"))
    assert failed.returncode == 2
    assert "Missing required columns: success" in failed.stderr
    assert "Traceback" not in failed.stderr
