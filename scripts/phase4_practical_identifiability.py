"""Practical identifiability under positive noise, anchor error, missing edges, and misspecification."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.analysis import holm_adjust
from jengalab.phase4.graph_identifiability import geometric_graph_recover_multi_anchor


GRAPHS = {
    "chain": [(1, 2), (2, 3), (3, 4)],
    "star": [(1, 2), (1, 3), (1, 4)],
    "triangle": [(1, 2), (2, 3), (1, 3)],
    "square_diagonal": [(1, 2), (2, 3), (3, 4), (1, 4), (1, 3)],
}
CONDITIONS = {
    "exact": (0.0, 0.0, False, "geometric"),
    "ratio_noise_1pct": (0.01, 0.0, False, "geometric"),
    "ratio_noise_5pct": (0.05, 0.0, False, "geometric"),
    "ratio_noise_10pct": (0.10, 0.0, False, "geometric"),
    "anchor_noise_1pct": (0.0, 0.01, False, "geometric"),
    "anchor_noise_5pct": (0.0, 0.05, False, "geometric"),
    "missing_edge": (0.0, 0.0, True, "geometric"),
    "wrong_rule": (0.0, 0.0, False, "max"),
}


def mix(rule: str, a: float, b: float) -> float:
    return max(a, b) if rule == "max" else math.sqrt(a * b)


def run_cell(graph_name: str, condition: str, n_seeds: int = 200) -> list[dict]:
    ratio_sigma, anchor_sigma, missing, generation_rule = CONDITIONS[condition]
    rows = []
    for seed in range(52001, 52001 + n_seeds):
        rng = np.random.default_rng(seed)
        nodes = sorted({node for edge in GRAPHS[graph_name] for node in edge})
        truth = {node: float(np.clip(rng.lognormal(np.log(0.5), 0.35), 0.05, 1.2)) for node in nodes}
        edges = list(GRAPHS[graph_name])
        if missing:
            edges.pop(int(rng.integers(len(edges))))
        observed_edges = []
        for left, right in edges:
            ratio = mix(generation_rule, truth[left], truth[right])
            if ratio_sigma:
                ratio *= float(np.exp(rng.normal(-0.5 * ratio_sigma**2, ratio_sigma)))
            observed_edges.append((left, right, ratio))
        anchor = 1
        anchor_value = truth[anchor]
        if anchor_sigma:
            anchor_value *= float(np.exp(rng.normal(-0.5 * anchor_sigma**2, anchor_sigma)))
        recovery = geometric_graph_recover_multi_anchor(nodes, observed_edges, {anchor: anchor_value})
        incident = {node: [] for node in nodes}
        for left, right, ratio in observed_edges:
            incident[left].append(ratio)
            incident[right].append(ratio)
        estimates = {
            "prior": {node: 0.5 for node in nodes},
            "aggregate_max_incident": {node: (max(incident[node]) if incident[node] else 0.5) for node in nodes},
            "graph_ls": recovery.friction,
            "oracle": truth,
        }
        for method, estimate in estimates.items():
            if not estimate:
                continue
            errors = np.array([estimate[node] - truth[node] for node in nodes])
            rows.append(
                {
                    "graph": graph_name,
                    "condition": condition,
                    "seed": seed,
                    "method": method,
                    "generation_rule": generation_rule,
                    "estimator_rule": "geometric_graph_ls" if method == "graph_ls" else "",
                    "structurally_identifiable": bool(recovery.structurally_identifiable),
                    "mae": float(np.mean(np.abs(errors))),
                    "bias": float(np.mean(errors)),
                    "recovery_status": recovery.estimate_status if method == "graph_ls" else "",
                    "condition_number": recovery.condition_number if method == "graph_ls" else None,
                    "residual": recovery.residual if method == "graph_ls" else None,
                    "truth_json": json.dumps(truth, sort_keys=True),
                    "estimate_json": json.dumps(estimate, sort_keys=True),
                }
            )
    return rows


def main() -> int:
    rows = []
    for graph in GRAPHS:
        for condition in CONDITIONS:
            rows.extend(run_cell(graph, condition))
    frame = pd.DataFrame(rows)
    output_dir = ROOT / "results" / "phase4_practical_identifiability"
    output_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_dir / "episodes.csv", index=False)
    summary = (
        frame.groupby(["graph", "condition", "method"])
        .agg(
            n=("seed", "size"),
            n_structurally_identifiable=("structurally_identifiable", "sum"),
            mae=("mae", "mean"),
            mae_std=("mae", "std"),
            bias=("bias", "mean"),
            mean_condition_number=("condition_number", "mean"),
            mean_residual=("residual", "mean"),
        )
        .reset_index()
    )
    summary.to_csv(output_dir / "summary.csv", index=False)
    paired_rows = []
    for (graph, condition), group in frame.groupby(["graph", "condition"]):
        wide = group.pivot(index="seed", columns="method", values="mae")
        differences = (wide["graph_ls"] - wide["aggregate_max_incident"]).dropna().to_numpy()
        if not len(differences):
            continue
        rng = np.random.default_rng(0)
        boot = differences[rng.integers(0, len(differences), size=(10000, len(differences)))].mean(axis=1)
        p_value = float(stats.wilcoxon(differences, alternative="two-sided", zero_method="wilcox").pvalue)
        eligible = bool(
            group["structurally_identifiable"].iloc[0]
            and CONDITIONS[condition][3] == "geometric"
        )
        paired_rows.append(
            {
                "graph": graph,
                "condition": condition,
                "generation_rule": CONDITIONS[condition][3],
                "structurally_identifiable": bool(group["structurally_identifiable"].iloc[0]),
                "recovery_eligible": eligible,
                "n_pairs": len(differences),
                "mean_mae_difference": float(differences.mean()),
                "ci_low": float(np.quantile(boot, 0.025)),
                "ci_high": float(np.quantile(boot, 0.975)),
                "p_value": p_value,
            }
        )
    paired = pd.DataFrame(paired_rows)
    paired["p_holm"] = holm_adjust(paired["p_value"])
    paired["direction"] = np.where(
        paired["p_holm"] >= 0.05,
        "inconclusive",
        np.where(paired["mean_mae_difference"] < 0, "improvement", "degradation"),
    )
    paired.to_csv(output_dir / "paired_graph_gain.csv", index=False)
    direction = (
        paired.groupby(["recovery_eligible", "direction"])
        .size()
        .rename("n")
        .reset_index()
    )
    direction.to_csv(output_dir / "direction_summary.csv", index=False)
    report = output_dir.parent / "phase4_practical_identifiability_report.txt"
    report.write_text(
        summary.to_string(index=False)
        + "\n\npaired graph gain (graph_ls minus aggregate_max_incident)\n"
        + paired.to_string(index=False)
        + "\n\ndirectional summary\n"
        + direction.to_string(index=False),
        encoding="utf-8",
    )
    print(summary.to_string(index=False))
    print("\npaired graph gain")
    print(paired.to_string(index=False))
    print("\ndirectional summary")
    print(direction.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
