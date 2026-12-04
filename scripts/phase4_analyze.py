"""Analyze Phase-4 graph, saturated-contact, and common-state experiments."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.analysis import holm_adjust


def graph_summary() -> pd.DataFrame:
    frame = pd.read_json(ROOT / "results" / "phase4_graph_synthetic_exact.jsonl", lines=True)
    geometric = frame.loc[frame["rule"] == "geometric"].copy()
    geo = (
        geometric.groupby(["graph", "noise", "anchored"])
        .agg(
            n=("seed", "size"),
            mae=("mae", "mean"),
            structural_rate=("structurally_identifiable", "mean"),
            data_consistency_rate=("data_consistent", "mean"),
            identifiable_rate=("identifiable", "mean"),
            mean_residual=("residual", "mean"),
        )
        .reset_index()
    )
    geo["rule"] = "geometric"
    bounds = frame.loc[(frame["rule"] != "geometric") & (frame["status"] == "feasible")].copy()
    bound = (
        bounds.groupby(["graph", "rule", "anchored"])
        .agg(
            n=("seed", "size"),
            point_identification_rate=("point_identification_rate", "mean"),
            bound_coverage=("bound_coverage", "mean"),
            mean_bound_width=("mean_bound_width", "mean"),
            mean_assignments=("n_assignments", "mean"),
        )
        .reset_index()
    )
    bound["noise"] = 0.0
    columns = [
        "graph", "rule", "noise", "anchored", "n", "mae", "structural_rate",
        "data_consistency_rate", "identifiable_rate", "mean_residual",
        "point_identification_rate", "bound_coverage", "mean_bound_width", "mean_assignments",
    ]
    return pd.concat([geo.reindex(columns=columns), bound.reindex(columns=columns)], ignore_index=True)


def saturated_summary() -> pd.DataFrame:
    records = [json.loads(line) for line in (ROOT / "results" / "phase4_saturated_jenga.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = []
    for record in records:
        truth = float(record["true_target_friction"])
        for method, value in (
            ("aggregate_direct", record["aggregate_ratio"]),
            ("saturated_upper_bound", record["saturated_upper_bound"]),
            ("anchor_48", record["anchor_48_recovery"]),
            ("best_anchor", record["best_anchor_recovery"]),
        ):
            if value is None:
                continue
            rows.append(
                {
                    "rule": record["rule"],
                    "seed": record["seed"],
                    "method": method,
                    "truth": truth,
                    "estimate": float(value),
                    "abs_error": abs(float(value) - truth),
                    "error": float(value) - truth,
                    "upper_cover": float(value) >= truth if record["rule"] == "max" and method == "saturated_upper_bound" else None,
                }
            )
    frame = pd.DataFrame(rows)
    return (
        frame.groupby(["rule", "method"])
        .agg(
            n=("seed", "size"),
            mae=("abs_error", "mean"),
            bias=("error", "mean"),
            upper_bound_coverage=("upper_cover", "mean"),
        )
        .reset_index()
    )


def common_state_summary(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    frame = pd.read_json(path, lines=True)
    rows = []
    for left, right in (("max", "geometric"), ("max", "min"), ("geometric", "min")):
        a = frame.loc[frame["rule"] == left].set_index("seed").sort_index()
        b = frame.loc[frame["rule"] == right].set_index("seed").sort_index()
        for metric in ("success", "safety_violation", "structural_collapse", "target_lost"):
            differences = (a[metric].astype(int) - b[metric].astype(int)).to_numpy()
            n = len(differences)
            observed = abs(float(differences.mean()))
            if n <= 16:
                signs = ((np.arange(1 << n, dtype=np.uint32)[:, None] >> np.arange(n)) & 1) * 2 - 1
                p_value = float(np.mean(np.abs(signs @ differences / n) >= observed - 1e-12))
            else:
                p_value = float(
                    stats.permutation_test(
                        (differences,),
                        statistic=np.mean,
                        permutation_type="samples",
                        n_resamples=10000,
                        alternative="two-sided",
                        random_state=0,
                    ).pvalue
                )
            rng = np.random.default_rng(0)
            boot = differences[rng.integers(0, n, size=(10000, n))].mean(axis=1)
            rows.append(
                {
                    "contrast": f"{left}_minus_{right}",
                    "metric": metric,
                    "mean_difference": float(differences.mean()),
                    "ci_low": float(np.quantile(boot, 0.025)),
                    "ci_high": float(np.quantile(boot, 0.975)),
                    "p_value": p_value,
                }
            )
    result = pd.DataFrame(rows)
    result["p_holm"] = holm_adjust(result["p_value"])
    return result


def sensitivity_summary() -> pd.DataFrame:
    frame = pd.read_json(ROOT / "results" / "phase4_saturated_sensitivity.jsonl", lines=True)
    rows = []
    for (condition, rule), group in frame.groupby(["condition", "rule"]):
        if rule == "geometric":
            values = group[["anchor_recovery", "true_target_friction"]].dropna()
            error = (values["anchor_recovery"] - values["true_target_friction"]).abs()
            recovery_mae = float(error.mean()) if len(error) else None
            coverage = None
        else:
            values = group[["upper_bound", "true_target_friction"]].dropna()
            error = (values["upper_bound"] - values["true_target_friction"]).abs()
            recovery_mae = float(error.mean()) if len(error) else None
            coverage = float((values["upper_bound"] >= values["true_target_friction"]).mean()) if len(values) else None
        rows.append(
            {
                "condition": condition,
                "rule": rule,
                "n": len(group),
                "recovery_or_bound_mae": recovery_mae,
                "upper_bound_coverage": coverage,
                "contact_mae": float(group["contact_mae"].mean()),
                "mean_saturated_contacts": float(group["n_saturated_contacts"].mean()),
                "mean_probe_duration_s": float(group["probe_duration_s"].mean()),
            }
        )
    return pd.DataFrame(rows)


def decision_summary(path: Path) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    if not path.exists():
        return None
    frame = pd.read_json(path, lines=True)
    grouped = (
        frame.groupby("method")
        .agg(
            n=("seed", "size"),
            successes=("success", "sum"),
            safety_violations=("safety_violation", "sum"),
            structural_collapses=("structural_collapse", "sum"),
            abstentions=("failure_reason", lambda values: int((values == "risk_abstention").sum())),
            target_lost=("target_lost", "sum"),
        )
        .reset_index()
    )
    grouped["success_rate"] = grouped["successes"] / grouped["n"]
    grouped["safety_rate"] = grouped["safety_violations"] / grouped["n"]
    grouped["utility"] = grouped["success_rate"] - grouped["safety_rate"]
    anchor = frame.loc[frame["method"] == "anchor_abstain"].set_index("seed").sort_index()
    rows = []
    for baseline in ("no_probe", "oracle_abstain"):
        base = frame.loc[frame["method"] == baseline].set_index("seed").sort_index()
        for metric in ("success", "safety_violation"):
            differences = (anchor[metric].astype(int) - base[metric].astype(int)).to_numpy()
            n = len(differences)
            observed = abs(float(differences.mean()))
            if n <= 16:
                signs = ((np.arange(1 << n, dtype=np.uint32)[:, None] >> np.arange(n)) & 1) * 2 - 1
                p_value = float(np.mean(np.abs(signs @ differences / n) >= observed - 1e-12))
            else:
                p_value = float(
                    stats.permutation_test(
                        (differences,),
                        statistic=np.mean,
                        permutation_type="samples",
                        n_resamples=10000,
                        alternative="two-sided",
                        random_state=0,
                    ).pvalue
                )
            rng = np.random.default_rng(0)
            boot = differences[rng.integers(0, n, size=(10000, n))].mean(axis=1)
            rows.append(
                {
                    "baseline": baseline,
                    "metric": metric,
                    "mean_difference": float(differences.mean()),
                    "ci_low": float(np.quantile(boot, 0.025)),
                    "ci_high": float(np.quantile(boot, 0.975)),
                    "p_value": p_value,
                }
            )
    paired = pd.DataFrame(rows)
    paired["p_holm"] = holm_adjust(paired["p_value"])
    return grouped, paired


def practical_summary() -> pd.DataFrame:
    return pd.read_csv(ROOT / "results" / "phase4_practical_identifiability" / "summary.csv")


def practical_paired_summary() -> pd.DataFrame:
    return pd.read_csv(ROOT / "results" / "phase4_practical_identifiability" / "paired_graph_gain.csv")


def practical_direction_summary() -> pd.DataFrame:
    return pd.read_csv(ROOT / "results" / "phase4_practical_identifiability" / "direction_summary.csv")


def jenga_noise_summary() -> pd.DataFrame:
    return pd.read_csv(ROOT / "results" / "phase4_jenga_noise_identifiability" / "summary.csv")


def contact_trace_summary() -> pd.DataFrame:
    records = [json.loads(line) for line in (ROOT / "results" / "phase4_contact_trace_audit.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = []
    for record in records:
        truth = float(record["oracle"]["true_target_friction"])
        observable = record["observable"]
        values = []
        if record["rule"] == "max":
            values.append(("speed_upper_bound", observable["speed_upper_bound"]))
        else:
            values.append(("speed_anchor_recovery", observable["speed_anchor_recovery"]))
        for method, value in values:
            if value is None:
                continue
            rows.append(
                {
                    "rule": record["rule"],
                    "seed": record["seed"],
                    "method": method,
                    "truth": truth,
                    "estimate": float(value),
                    "abs_error": abs(float(value) - truth),
                    "error": float(value) - truth,
                    "upper_cover": float(value) >= truth,
                    "neighbor_max_mae": observable["neighbor_max_mae"],
                    "neighbor_max_max_abs_error": observable["neighbor_max_max_abs_error"],
                }
            )
    frame = pd.DataFrame(rows)
    return (
        frame.groupby(["rule", "method"])
        .agg(
            n=("seed", "size"),
            mae=("abs_error", "mean"),
            bias=("error", "mean"),
            upper_bound_coverage=("upper_cover", "mean"),
            neighbor_max_mae=("neighbor_max_mae", "mean"),
            neighbor_max_max_abs_error=("neighbor_max_max_abs_error", "max"),
        )
        .reset_index()
    )


def friction_cone_summary() -> pd.DataFrame:
    records = [json.loads(line) for line in (ROOT / "results" / "phase4_friction_cone.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = []
    for record in records:
        for stage in ("at_1mm", "sustained_10mm"):
            snapshot = record.get(stage)
            if snapshot:
                rows.append({"cone": record["cone"], "stage": stage, "angle_deg": record["angle_deg"], "seed": record["seed"], **snapshot})
    frame = pd.DataFrame(rows)
    return (
        frame.groupby(["cone", "stage", "angle_deg"])
        .agg(
            n=("seed", "size"),
            tangent_l1_ratio=("tangent_l1_ratio", "mean"),
            tangent_norm_ratio=("tangent_norm_ratio", "mean"),
            tangent_max_component_ratio=("tangent_max_component_ratio", "mean"),
            cone_ratio=("cone_ratio", "mean"),
            applied_force_n=("force_n", "mean"),
            displacement_m=("displacement_m", "mean"),
            slip_speed=("slip_speed", "mean"),
        )
        .reset_index()
    )


def main() -> int:
    output_dir = ROOT / "results" / "phase4_analysis"
    output_dir.mkdir(parents=True, exist_ok=True)
    graph = graph_summary()
    saturated = saturated_summary()
    common = common_state_summary(ROOT / "results" / "phase4_common_state_extraction.jsonl")
    confirmation = common_state_summary(ROOT / "results" / "phase4_common_state_confirmation.jsonl")
    sensitivity = sensitivity_summary()
    decision_dev = decision_summary(ROOT / "results" / "phase4_geometric_decision_dev.jsonl")
    decision_test = decision_summary(ROOT / "results" / "phase4_geometric_decision_test.jsonl")
    cone = friction_cone_summary()
    contact_trace = contact_trace_summary()
    practical = practical_summary()
    practical_paired = practical_paired_summary()
    practical_direction = practical_direction_summary()
    jenga_noise = jenga_noise_summary()
    graph.to_csv(output_dir / "graph_summary.csv", index=False)
    saturated.to_csv(output_dir / "saturated_summary.csv", index=False)
    sensitivity.to_csv(output_dir / "sensitivity_summary.csv", index=False)
    cone.to_csv(output_dir / "friction_cone_summary.csv", index=False)
    contact_trace.to_csv(output_dir / "contact_trace_summary.csv", index=False)
    practical.to_csv(output_dir / "practical_identifiability_summary.csv", index=False)
    practical_paired.to_csv(output_dir / "practical_identifiability_paired.csv", index=False)
    practical_direction.to_csv(output_dir / "practical_identifiability_direction.csv", index=False)
    jenga_noise.to_csv(output_dir / "jenga_noise_summary.csv", index=False)
    if common is not None:
        common.to_csv(output_dir / "common_state_paired.csv", index=False)
    if confirmation is not None:
        confirmation.to_csv(output_dir / "common_state_confirmation_paired.csv", index=False)
    if decision_dev is not None:
        decision_dev[0].to_csv(output_dir / "decision_dev_summary.csv", index=False)
        decision_dev[1].to_csv(output_dir / "decision_dev_paired.csv", index=False)
    if decision_test is not None:
        decision_test[0].to_csv(output_dir / "decision_test_summary.csv", index=False)
        decision_test[1].to_csv(output_dir / "decision_test_paired.csv", index=False)
    print("graph")
    print(graph.to_string(index=False))
    print("\nsaturated")
    print(saturated.to_string(index=False))
    if common is not None:
        print("\ncommon state pilot")
        print(common.to_string(index=False))
    if confirmation is not None:
        print("\ncommon state confirmation")
        print(confirmation.to_string(index=False))
    print("\nsensitivity")
    print(sensitivity.to_string(index=False))
    if decision_dev is not None:
        print("\ndecision dev")
        print(decision_dev[0].to_string(index=False))
        print(decision_dev[1].to_string(index=False))
    if decision_test is not None:
        print("\ndecision test")
        print(decision_test[0].to_string(index=False))
        print(decision_test[1].to_string(index=False))
    print("\nfriction cone")
    print(cone.to_string(index=False))
    print("\ncontact trace audit")
    print(contact_trace.to_string(index=False))
    print("\npractical identifiability")
    print(practical.to_string(index=False))
    print("\npractical paired graph gain")
    print(practical_paired.to_string(index=False))
    print("\npractical directional summary")
    print(practical_direction.to_string(index=False))
    print("\nJenga noise identifiability")
    print(jenga_noise.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
