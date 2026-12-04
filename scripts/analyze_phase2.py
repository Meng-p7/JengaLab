"""Analyze Phase-2 episode JSONL with Wilson intervals and Holm-adjusted pairs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase2.analysis import compare_to_baseline, load_results, summarize


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--baseline")
    parser.add_argument("--group-by", action="append")
    parser.add_argument("--metrics", nargs="+", default=["success", "structural_collapse"])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--alpha", type=float, default=0.05)
    args = parser.parse_args()

    frame = load_results(args.input)
    group_by = args.group_by or ["algorithm"]
    summary = summarize(frame, group_by=group_by)
    comparisons = None
    if args.baseline:
        comparisons = compare_to_baseline(
            frame,
            args.baseline,
            metrics=args.metrics,
            random_state=args.seed,
            alpha=args.alpha,
        )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.output_dir / "grouped_summary.csv", index=False)
    if comparisons is not None:
        comparisons.to_csv(args.output_dir / "paired_comparisons.csv", index=False)
    payload = {
        "schema_version": 1,
        "input": str(args.input),
        "n_episodes": int(len(frame)),
        "n_scenarios": int(frame["scenario_id"].nunique()),
        "group_by": group_by,
        "summary": summary.to_dict(orient="records"),
        "paired_comparisons": None if comparisons is None else comparisons.to_dict(orient="records"),
        "caveats": [
            "Single-proportion intervals use Wilson score limits.",
            "Paired effect intervals are percentile bootstrap intervals.",
            "Holm adjustment is applied within the supplied metric family only.",
            "Secondary endpoints and OOD analyses remain exploratory unless pre-registered.",
        ],
    }
    (args.output_dir / "summary.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(json.dumps({"episodes": len(frame), "output_dir": str(args.output_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
