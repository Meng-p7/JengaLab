"""Synthetic graph identifiability experiment using exact feasible sets."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase4.feasible import max_min_feasible_bounds
from jengalab.phase4.graph_identifiability import geometric_graph_recover_multi_anchor


GRAPHS = {
    "chain": [(1, 2), (2, 3), (3, 4)],
    "star": [(1, 2), (1, 3), (1, 4)],
    "triangle": [(1, 2), (2, 3), (1, 3)],
    "square_diagonal": [(1, 2), (2, 3), (3, 4), (1, 4), (1, 3)],
    "disconnected": [(1, 2), (3, 4)],
}


def mix(rule: str, a: float, b: float) -> float:
    if rule == "max":
        return max(a, b)
    if rule == "min":
        return min(a, b)
    return float(np.sqrt(a * b))


def run_one(payload):
    graph_name, rule, noise, anchored, seed = payload
    rng = np.random.default_rng(seed)
    nodes = sorted({node for edge in GRAPHS[graph_name] for node in edge})
    truth = {node: float(np.clip(rng.lognormal(np.log(0.5), 0.35), 0.05, 1.2)) for node in nodes}
    edges = []
    for left, right in GRAPHS[graph_name]:
        ratio = mix(rule, truth[left], truth[right])
        if noise:
            ratio *= float(rng.normal(1.0, noise))
            ratio = max(ratio, 1e-6)
        edges.append((left, right, ratio))
    anchors = {1: truth[1]} if anchored else {}

    if rule == "geometric":
        result = geometric_graph_recover_multi_anchor(nodes, edges, anchors)
        errors = {node: abs(result.friction[node] - truth[node]) for node in nodes}
        covers = {node: result.friction[node] >= truth[node] for node in nodes}
        return {
            "graph": graph_name,
            "rule": rule,
            "noise": noise,
            "anchored": anchored,
            "seed": seed,
            "truth": truth,
            "estimate": result.friction,
            "mae": float(np.mean(list(errors.values()))),
            "upper_bound_coverage": float(np.mean(list(covers.values()))),
            "structurally_identifiable": result.structurally_identifiable,
            "data_consistent": result.data_consistent,
            "identifiable": result.identifiable,
            "estimate_status": result.estimate_status,
            "rank": result.rank,
            "residual": result.residual,
        }

    if noise:
        return {
            "graph": graph_name,
            "rule": rule,
            "noise": noise,
            "anchored": anchored,
            "seed": seed,
            "status": "not_run_noisy_exact_bounds",
        }
    result = max_min_feasible_bounds(nodes, edges, rule, anchors)
    if not result.feasible:
        return {
            "graph": graph_name,
            "rule": rule,
            "noise": noise,
            "anchored": anchored,
            "seed": seed,
            "status": "infeasible",
        }
    widths = []
    covers = []
    for node in nodes:
        upper = result.upper[node]
        covers.append(result.lower[node] - 1e-12 <= truth[node] and (upper is None or truth[node] <= upper + 1e-12))
        widths.append(float("inf") if upper is None else upper - result.lower[node])
    return {
        "graph": graph_name,
        "rule": rule,
        "noise": noise,
        "anchored": anchored,
        "seed": seed,
        "truth": truth,
        "lower": result.lower,
        "upper": result.upper,
        "point_identified": result.point_identified,
        "point_identification_rate": float(np.mean(list(result.point_identified.values()))),
        "bound_coverage": float(np.mean(covers)),
        "mean_bound_width": float(np.mean(widths)),
        "n_assignments": result.n_assignments,
        "status": "feasible",
    }


def main() -> int:
    tasks = [
        (graph, rule, noise, anchored, seed)
        for graph in GRAPHS
        for rule in ("max", "geometric", "min")
        for noise in ((0.0, 0.01, 0.05) if rule == "geometric" else (0.0,))
        for anchored in (False, True)
        for seed in (45001, 45002, 45003)
    ]
    rows = [run_one(task) for task in tasks]
    output = ROOT / "results" / "phase4_graph_synthetic_exact.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"rows": len(rows), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
