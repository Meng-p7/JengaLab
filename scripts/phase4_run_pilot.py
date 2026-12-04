"""Phase-4 dev pilot for same-block decision policies."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase4.benchmark import Phase4Scenario, build_env, run_episode, write_jsonl
from jengalab.phase4.policies import NoProbePolicy, SameBlockMeanPolicy, SameBlockUpperBoundPolicy


def run_one(payload):
    method, seed, threshold = payload
    scenario = Phase4Scenario(f"phase4-dev-{seed}", seed, "dev")
    env = build_env(scenario)
    if method == "no_probe":
        policy = NoProbePolicy()
    elif method == "mean":
        policy = SameBlockMeanPolicy()
    elif method == "upper":
        policy = SameBlockUpperBoundPolicy()
    else:
        raise ValueError(method)
    row = run_episode(env, scenario, policy, threshold=threshold)
    row["method"] = method
    return row


def main() -> int:
    tasks = [
        (method, seed, 0.62)
        for method in ("no_probe", "mean", "upper")
        for seed in range(43001, 43007)
    ]
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(run_one, tasks))
    write_jsonl(rows, ROOT / "results" / "phase4_pilot.jsonl")
    print(json.dumps({"rows": len(rows), "output": "results/phase4_pilot.jsonl"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
