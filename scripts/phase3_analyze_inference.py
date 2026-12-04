"""Evaluate contact-resolved friction inference on fresh Phase-3 Jenga data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase3.inference import PairwiseFrictionPosterior, aggregate_direct_posterior


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "results" / "phase3_jenga_mixing.jsonl")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results" / "phase3_inference_analysis")
    parser.add_argument("--risk-threshold", type=float, default=0.62)
    args = parser.parse_args()
    records = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines()]
    grid = np.linspace(0.05, 1.0, 191)
    prior = np.ones_like(grid)
    rows = []
    for record in records:
        split = "dev" if record["seed"] <= 35006 else "test"
        truth = float(record["true_target_friction"])
        direct = aggregate_direct_posterior(record["aggregate_ratio"], grid, prior, truth=truth)
        rows.append(
            {
                "split": split,
                "mixing_rule": record["mixing_rule"],
                "method": "aggregate_direct",
                "seed": record["seed"],
                "truth": truth,
                "mean": direct.mean,
                "std": direct.std,
                "ci_low": direct.ci_low,
                "ci_high": direct.ci_high,
                "log_score": direct.log_score,
            }
        )
        for rule in ("max", "geometric", "min"):
            posterior = PairwiseFrictionPosterior(grid, prior)
            summary = posterior.infer(record["contacts"], rule, truth=truth)
            rows.append(
                {
                    "split": split,
                    "mixing_rule": record["mixing_rule"],
                    "method": f"pairwise_{rule}",
                    "seed": record["seed"],
                    "truth": truth,
                    "mean": summary.mean,
                    "std": summary.std,
                    "ci_low": summary.ci_low,
                    "ci_high": summary.ci_high,
                    "log_score": summary.log_score,
                }
            )
    frame = pd.DataFrame(rows)
    frame["covered"] = (frame["ci_low"] <= frame["truth"]) & (frame["truth"] <= frame["ci_high"])
    frame["abs_error"] = (frame["mean"] - frame["truth"]).abs()
    frame["error"] = frame["mean"] - frame["truth"]
    frame["true_high_risk"] = frame["truth"] > args.risk_threshold
    frame["predicted_high_risk"] = frame["mean"] > args.risk_threshold
    frame["true_positive"] = frame["true_high_risk"] & frame["predicted_high_risk"]
    frame["false_negative"] = frame["true_high_risk"] & ~frame["predicted_high_risk"]
    frame["false_positive"] = ~frame["true_high_risk"] & frame["predicted_high_risk"]
    summary = (
        frame.groupby(["split", "mixing_rule", "method"])
        .agg(
            n=("seed", "size"),
            mae=("abs_error", "mean"),
            bias=("error", "mean"),
            coverage95=("covered", "mean"),
            mean_std=("std", "mean"),
            mean_log_score=("log_score", "mean"),
            risk_accuracy=("predicted_high_risk", lambda x: 0.0),
            false_negative_rate=("false_negative", "mean"),
            false_positive_rate=("false_positive", "mean"),
        )
        .reset_index()
    )
    accuracy = frame.groupby(["split", "mixing_rule", "method"]).apply(
        lambda group: float((group["true_high_risk"] == group["predicted_high_risk"]).mean()),
        include_groups=False,
    )
    summary["risk_accuracy"] = summary.set_index(["split", "mixing_rule", "method"]).index.map(accuracy)
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_dir / "posterior_rows.csv", index=False)
    summary.to_csv(output_dir / "summary.csv", index=False)
    print(summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
