"""Positive-noise sensitivity of cone-aware Jenga contact observables."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def lognormal_multiplier(rng: np.random.Generator, cv: float) -> float:
    if cv == 0:
        return 1.0
    sigma = math.sqrt(math.log1p(cv * cv))
    return float(np.exp(rng.normal(-0.5 * sigma * sigma, sigma)))


def bootstrap_ci(values: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    if len(values) <= 1:
        return float(values[0]), float(values[0])
    means = values[rng.integers(0, len(values), size=(10000, len(values)))].mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def main() -> int:
    records = [
        json.loads(line)
        for line in (ROOT / "results" / "phase4_contact_trace_audit.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    rng = np.random.default_rng(53001)
    rows = []
    for record in records:
        truth = float(record["oracle"]["true_target_friction"])
        rule = record["rule"]
        observable = record["observable"]
        if rule == "geometric":
            ratio = float(observable["speed_anchor_ratio"])
            anchor_mu = float(record["oracle"]["anchor_48_true_friction"])
            for noise in (0.0, 0.01, 0.05, 0.10):
                for replicate in range(200):
                    noisy_ratio = ratio * lognormal_multiplier(rng, noise)
                    noisy_anchor = anchor_mu * lognormal_multiplier(rng, noise)
                    estimate = noisy_ratio**2 / noisy_anchor
                    rows.append(
                        {
                            "rule": rule,
                            "seed": record["seed"],
                            "noise": noise,
                            "replicate": replicate,
                            "method": "anchor_recovery",
                            "estimate": estimate,
                            "abs_error": abs(estimate - truth),
                            "coverage": None,
                            "excess": None,
                        }
                    )
        else:
            per_neighbor = [float(value) for value in observable["speed_neighbor_ratios"].values()]
            for noise in (0.0, 0.01, 0.05, 0.10):
                for replicate in range(200):
                    noisy = [value * lognormal_multiplier(rng, noise) for value in per_neighbor]
                    upper_estimate = min(noisy)
                    rows.append(
                        {
                            "rule": rule,
                            "seed": record["seed"],
                            "noise": noise,
                            "replicate": replicate,
                            "method": "noisy_upper_estimate",
                            "estimate": upper_estimate,
                            "abs_error": None,
                            "coverage": float(upper_estimate >= truth),
                            "excess": upper_estimate - truth,
                        }
                    )
    frame = pd.DataFrame(rows)
    output_dir = ROOT / "results" / "phase4_jenga_noise_identifiability"
    output_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_dir / "replicates.csv", index=False)
    seed_summary = (
        frame.groupby(["rule", "method", "noise", "seed"])
        .agg(
            mae=("abs_error", "mean"),
            coverage=("coverage", "mean"),
            mean_excess=("excess", "mean"),
        )
        .reset_index()
    )
    summary_rows = []
    for (rule, method, noise), group in seed_summary.groupby(["rule", "method", "noise"]):
        rng_ci = np.random.default_rng(0)
        row = {
            "rule": rule,
            "method": method,
            "noise": noise,
            "n_seeds": len(group),
            "n_replicates": 200,
            "mae": float(group["mae"].mean()),
            "coverage": float(group["coverage"].mean()),
            "mean_excess": float(group["mean_excess"].mean()),
        }
        if method == "anchor_recovery":
            pooled = frame.loc[
                (frame["rule"] == rule) & (frame["method"] == method) & (frame["noise"] == noise), "abs_error"
            ].to_numpy()
            row["p95_abs_error"] = float(np.quantile(pooled, 0.95))
            row["mae_ci_low"], row["mae_ci_high"] = bootstrap_ci(group["mae"].to_numpy(), rng_ci)
        else:
            row["p95_abs_error"] = None
            row["coverage_ci_low"], row["coverage_ci_high"] = bootstrap_ci(group["coverage"].to_numpy(), rng_ci)
        summary_rows.append(row)
    summary = pd.DataFrame(summary_rows)
    seed_summary.to_csv(output_dir / "seed_summary.csv", index=False)
    summary.to_csv(output_dir / "summary.csv", index=False)
    print(summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
