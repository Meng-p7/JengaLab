"""Analyze episode-level JSONL/CSV experiment results.

Example:
    .venv/Scripts/python.exe scripts/analyze_results.py \
        --input results/episodes.jsonl --output-dir results/analysis \
        --baseline random --metric success --metric wall_time
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.analysis import (  # noqa: E402
    AnalysisError,
    failure_reason_counts,
    grouped_summaries,
    load_results,
    paired_comparisons,
    plot_results,
)


def _json_safe(value: object) -> object:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, pd.DataFrame):
        return _json_safe(value.to_dict(orient="records"))
    if value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if math.isfinite(float(value)) else None
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, Path):
        return str(value)
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Episode JSONL or CSV file")
    parser.add_argument("--output-dir", required=True, type=Path, help="Directory for reports and figures")
    parser.add_argument(
        "--group-by",
        action="append",
        help="Summary grouping column (repeatable; default: algorithm)",
    )
    parser.add_argument("--baseline", help="Algorithm to use as the paired-comparison baseline")
    parser.add_argument(
        "--metric",
        action="append",
        help="Paired comparison metric (repeatable; default: success)",
    )
    parser.add_argument("--confidence", type=float, default=0.95, help="CI level (default: 0.95)")
    parser.add_argument("--bootstrap", type=int, default=10_000, help="Bootstrap resamples")
    parser.add_argument("--seed", type=int, default=0, help="Bootstrap/permutation random seed")
    parser.add_argument("--alpha", type=float, default=0.05, help="Exploratory p-value threshold")
    parser.add_argument(
        "--formats",
        nargs="+",
        choices=("png", "svg"),
        default=["png", "svg"],
        help="Figure formats (default: png svg)",
    )
    parser.add_argument("--no-plots", action="store_true", help="Skip figure generation")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        frame = load_results(args.input)
        group_by = args.group_by or ["algorithm"]
        metrics = args.metric or ["success"]
        summaries = grouped_summaries(
            frame,
            group_by=group_by,
            confidence=args.confidence,
            n_bootstrap=args.bootstrap,
            random_state=args.seed,
        )
        failures = failure_reason_counts(frame, group_by=group_by)
        comparisons = None
        if args.baseline:
            comparisons = paired_comparisons(
                frame,
                baseline=args.baseline,
                metrics=metrics,
                confidence=args.confidence,
                n_bootstrap=args.bootstrap,
                random_state=args.seed,
                alpha=args.alpha,
            )

        figures = []
        if not args.no_plots:
            figures = plot_results(
                frame,
                args.output_dir,
                group_by=group_by,
                confidence=args.confidence,
                n_bootstrap=args.bootstrap,
                random_state=args.seed,
                formats=args.formats,
            )

        args.output_dir.mkdir(parents=True, exist_ok=True)
        summaries.to_csv(args.output_dir / "grouped_summary.csv", index=False)
        failures.to_csv(args.output_dir / "failure_reason_counts.csv", index=False)
        if comparisons is not None:
            comparisons.to_csv(args.output_dir / "paired_comparisons.csv", index=False)

        payload = {
            "schema_version": 1,
            "input": str(args.input),
            "n_episodes": int(len(frame)),
            "n_algorithms": int(frame["algorithm"].nunique()),
            "n_scenarios": int(frame["scenario_id"].nunique()),
            "n_seeds": int(frame["seed"].nunique()),
            "parameters": {
                "group_by": group_by,
                "baseline": args.baseline,
                "metrics": metrics if args.baseline else [],
                "confidence": args.confidence,
                "bootstrap_resamples": args.bootstrap,
                "random_seed": args.seed,
                "alpha": args.alpha,
                "figure_formats": [] if args.no_plots else args.formats,
            },
            "grouped_summary": summaries,
            "failure_reason_counts": failures,
            "paired_comparisons": comparisons,
            "figures": figures,
            "caveats": [
                "Bootstrap intervals resample episodes and assume independent episodes.",
                "Paired comparisons use only shared scenario/seed identifiers with complete metric values.",
                "P values are exploratory and unadjusted for multiple comparisons.",
                "Nominal signals are not confirmatory significance claims; inspect sample sizes and design.",
            ],
        }
        output_json = args.output_dir / "summary.json"
        output_json.write_text(
            json.dumps(_json_safe(payload), indent=2, ensure_ascii=False, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        print(
            json.dumps(
                {
                    "episodes": len(frame),
                    "output_dir": str(args.output_dir),
                    "summary_json": str(output_json),
                    "figures": [str(path) for path in figures],
                },
                ensure_ascii=False,
            )
        )
        return 0
    except (AnalysisError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
