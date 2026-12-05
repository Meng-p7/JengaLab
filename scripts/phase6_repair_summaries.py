"""Repair pre-fix Phase-6 summary condition labels from raw target trials."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "results" / "phase6_noise"
KEYS = ["split", "rule", "target", "direction", "seed", "force_cv", "aggregator"]


def main() -> int:
    trials = pd.read_csv(
        INPUT / "target_trials.csv.gz",
        usecols=KEYS + ["dropout_rate"],
    )
    mapping = trials[KEYS + ["dropout_rate"]].drop_duplicates()
    if mapping.duplicated(KEYS).any():
        raise ValueError("target trials do not define a unique condition mapping")
    for name in ("seed_summary.csv", "neighbor_summary.csv.gz"):
        path = INPUT / name
        frame = pd.read_csv(path)
        if "dropout_rate" in frame.columns:
            frame = frame.rename(columns={"dropout_rate": "observed_dropout_rate"})
        frame = frame.drop(columns=[column for column in frame.columns if column.startswith("dropout_rate")])
        frame = frame.merge(mapping, on=KEYS, how="left", validate="many_to_one")
        if frame["dropout_rate"].isna().any():
            raise ValueError(f"missing condition mapping for {name}")
        if path.suffix == ".gz":
            frame.to_csv(path, index=False, compression="gzip")
        else:
            frame.to_csv(path, index=False)
        print(name, frame.shape)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
