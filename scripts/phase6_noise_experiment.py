"""Run Phase-6 force-noise and contact-dropout robustness experiments."""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import multiprocessing
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase6.noise_aggregation import AGGREGATORS, aggregate_noisy_trace


FORCE_CVS = (0.0, 0.01, 0.05, 0.10)
DROPOUT_RATES = (0.0, 0.05, 0.10)
NOISE_SEED_BASE = 63001

TARGET_FIELDS = [
    "split", "rule", "target", "direction", "seed", "force_cv", "dropout_rate", "replicate",
    "aggregator", "estimate", "abs_error", "covered", "excess", "anchor_selected", "n_selected_neighbors",
]
NEIGHBOR_FIELDS = [
    "split", "rule", "target", "direction", "seed", "force_cv", "dropout_rate", "aggregator",
    "neighbor", "mean_estimate", "mean_abs_error", "observed_dropout_rate", "mean_count",
]
SEED_FIELDS = [
    "split", "rule", "target", "direction", "seed", "force_cv", "dropout_rate", "aggregator",
    "mean_neighbor_abs_error", "observed_dropout_rate", "target_mae", "coverage", "mean_excess",
    "anchor_selection_rate", "safety_violation", "structural_collapse",
]


def read_rows(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def _trace_arrays(row: dict) -> tuple[np.ndarray, ...]:
    traces = row["traces"]
    observable = [item["observable"] for item in traces]
    return (
        np.asarray([item["other_block"] for item in observable], dtype=int),
        np.asarray([item["tangent_1"] for item in observable], dtype=float),
        np.asarray([item["tangent_2"] for item in observable], dtype=float),
        np.asarray([item["normal_force"] for item in observable], dtype=float),
        np.asarray([item["slip_speed"] for item in observable], dtype=float),
        np.asarray([item["cone_ratio"] for item in observable], dtype=float),
    )


def run_row(payload):
    split, row, replicates = payload
    neighbors, tangent_1, tangent_2, normal, slip, cone_ratio = _trace_arrays(row)
    reference: dict[int, float] = {}
    for neighbor, ratio, speed in zip(neighbors, cone_ratio, slip):
        if speed >= 1e-5:
            reference[int(neighbor)] = max(reference.get(int(neighbor), -np.inf), float(ratio))
    expected = {int(key): float(value) for key, value in row["oracle"]["neighbor_expected"].items()}
    truth = float(row["oracle"]["true_target_friction"])
    anchor = int(row["oracle"]["anchor_block"])
    anchor_mu = float(row["oracle"]["anchor_true_friction"])
    rule_index = 0 if row["rule"] == "max" else 1
    target_trials = []
    neighbor_accum = {
        (force_cv, dropout, aggregator, neighbor): {"estimate_sum": 0.0, "estimate_n": 0, "error_sum": 0.0, "dropouts": 0, "count_sum": 0}
        for force_cv in FORCE_CVS
        for dropout in DROPOUT_RATES
        for aggregator in AGGREGATORS
        for neighbor in reference
    }
    seed_accum = {
        (force_cv, dropout, aggregator): {"error_sum": 0.0, "error_n": 0, "dropouts": 0, "target_error_sum": 0.0, "target_n": 0, "covered_sum": 0.0, "covered_n": 0, "excess_sum": 0.0, "excess_n": 0, "anchor_selected": 0}
        for force_cv in FORCE_CVS
        for dropout in DROPOUT_RATES
        for aggregator in AGGREGATORS
    }
    for force_index, force_cv in enumerate(FORCE_CVS):
        for dropout_index, dropout in enumerate(DROPOUT_RATES):
            for replicate in range(replicates):
                seed_sequence = np.random.SeedSequence(
                    [NOISE_SEED_BASE, int(row["seed"]), int(row["target"]), int(row["direction"]) + 1, rule_index, force_index, dropout_index, replicate]
                )
                rng = np.random.default_rng(seed_sequence)
                results = aggregate_noisy_trace(
                    neighbors, tangent_1, tangent_2, normal, slip, force_cv, dropout, rng
                )
                for aggregator in AGGREGATORS:
                    values = results[aggregator].values
                    counts = results[aggregator].counts
                    for neighbor in reference:
                        key = (force_cv, dropout, aggregator, neighbor)
                        acc = neighbor_accum[key]
                        if neighbor in values:
                            estimate = float(values[neighbor])
                            error = abs(estimate - expected[neighbor])
                            acc["estimate_sum"] += estimate
                            acc["estimate_n"] += 1
                            acc["count_sum"] += int(counts.get(neighbor, 0))
                        else:
                            estimate = None
                            error = 1.0
                            acc["dropouts"] += 1
                        acc["error_sum"] += error
                    if row["rule"] == "max":
                        estimate = min(values.values()) if values else None
                        covered = float(estimate >= truth) if estimate is not None else 0.0
                        error = abs(estimate - truth) if estimate is not None else None
                        excess = estimate - truth if estimate is not None else None
                    else:
                        ratio = values.get(anchor)
                        estimate = float(ratio) ** 2 / anchor_mu if ratio is not None else None
                        covered = None
                        error = abs(estimate - truth) if estimate is not None else None
                        excess = None
                    target_trials.append(
                        {
                            "split": split,
                            "rule": row["rule"],
                            "target": row["target"],
                            "direction": row["direction"],
                            "seed": row["seed"],
                            "force_cv": force_cv,
                            "dropout_rate": dropout,
                            "replicate": replicate,
                            "aggregator": aggregator,
                            "estimate": estimate,
                            "abs_error": error,
                            "covered": covered,
                            "excess": excess,
                            "anchor_selected": anchor in values,
                            "n_selected_neighbors": len(values),
                        }
                    )
                    acc = seed_accum[(force_cv, dropout, aggregator)]
                    acc["error_sum"] += sum(
                        abs(float(values[neighbor]) - expected[neighbor]) if neighbor in values else 1.0
                        for neighbor in reference
                    )
                    acc["error_n"] += len(reference)
                    acc["dropouts"] += sum(neighbor not in values for neighbor in reference)
                    if error is not None:
                        acc["target_error_sum"] += error
                        acc["target_n"] += 1
                    if covered is not None:
                        acc["covered_sum"] += covered
                        acc["covered_n"] += 1
                    if excess is not None:
                        acc["excess_sum"] += excess
                        acc["excess_n"] += 1
                    acc["anchor_selected"] += int(anchor in values)
    neighbor_rows = []
    for (force_cv, dropout, aggregator, neighbor), acc in neighbor_accum.items():
        neighbor_rows.append(
            {
                "split": split,
                "rule": row["rule"],
                "target": row["target"],
                "direction": row["direction"],
                "seed": row["seed"],
                "force_cv": force_cv,
                "dropout_rate": dropout,
                "aggregator": aggregator,
                "neighbor": neighbor,
                "mean_estimate": acc["estimate_sum"] / acc["estimate_n"] if acc["estimate_n"] else None,
                "mean_abs_error": acc["error_sum"] / replicates,
                "observed_dropout_rate": acc["dropouts"] / replicates,
                "mean_count": acc["count_sum"] / replicates,
            }
        )
    seed_rows = []
    for (force_cv, dropout, aggregator), acc in seed_accum.items():
        seed_rows.append(
            {
                "split": split,
                "rule": row["rule"],
                "target": row["target"],
                "direction": row["direction"],
                "seed": row["seed"],
                "force_cv": force_cv,
                "dropout_rate": dropout,
                "aggregator": aggregator,
                "mean_neighbor_abs_error": acc["error_sum"] / acc["error_n"] if acc["error_n"] else None,
                "observed_dropout_rate": acc["dropouts"] / acc["error_n"] if acc["error_n"] else None,
                "target_mae": acc["target_error_sum"] / acc["target_n"] if acc["target_n"] else None,
                "coverage": acc["covered_sum"] / acc["covered_n"] if acc["covered_n"] else None,
                "mean_excess": acc["excess_sum"] / acc["excess_n"] if acc["excess_n"] else None,
                "anchor_selection_rate": acc["anchor_selected"] / replicates,
                "safety_violation": row["observable"]["probe"]["non_target_safety_violation"],
                "structural_collapse": row["observable"]["probe"]["structural_collapse"],
            }
        )
    return target_trials, neighbor_rows, seed_rows


def _writer(handle, fields):
    return csv.DictWriter(handle, fieldnames=fields)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--replicates", type=int, default=50)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results" / "phase6_noise")
    args = parser.parse_args()
    dev_path = ROOT / "results" / "phase5_contact_generalization.jsonl.gz"
    confirmatory_path = ROOT / "results" / "phase6_contact_traces.jsonl.gz"
    dev_rows = [row for row in read_rows(dev_path) if 61004 <= row["seed"] <= 61015]
    confirmatory_rows = read_rows(confirmatory_path)
    payloads = [("dev", row, args.replicates) for row in dev_rows] + [
        ("confirmatory", row, args.replicates) for row in confirmatory_rows
    ]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.output_dir / "target_trials.csv.gz", "wt", encoding="utf-8", newline="") as target_handle, gzip.open(
        args.output_dir / "neighbor_summary.csv.gz", "wt", encoding="utf-8", newline=""
    ) as neighbor_handle, open(args.output_dir / "seed_summary.csv", "wt", encoding="utf-8", newline="") as seed_handle:
        target_writer = _writer(target_handle, TARGET_FIELDS)
        neighbor_writer = _writer(neighbor_handle, NEIGHBOR_FIELDS)
        seed_writer = _writer(seed_handle, SEED_FIELDS)
        target_writer.writeheader()
        neighbor_writer.writeheader()
        seed_writer.writeheader()
        with multiprocessing.Pool(processes=4) as pool:
            for index, (target_rows, neighbor_rows, seed_rows) in enumerate(pool.imap(run_row, payloads, chunksize=1), start=1):
                target_writer.writerows(target_rows)
                neighbor_writer.writerows(neighbor_rows)
                seed_writer.writerows(seed_rows)
                if index % 24 == 0:
                    print(f"processed {index}/{len(payloads)} probes", flush=True)
    print(json.dumps({"probes": len(payloads), "replicates": args.replicates, "output_dir": str(args.output_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
