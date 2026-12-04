from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "phase4_practical_identifiability"


def test_directional_counts_match_independent_review():
    direction = pd.read_csv(OUTPUT / "direction_summary.csv")
    counts = {(row.recovery_eligible, row.direction): row.n for row in direction.itertuples()}
    assert counts[(True, "improvement")] == 26
    assert counts[(False, "improvement")] == 3
    assert counts[(False, "degradation")] == 2
    assert counts[(False, "inconclusive")] == 1


def test_missing_edge_chain_and_star_are_not_recovery_evidence():
    paired = pd.read_csv(OUTPUT / "paired_graph_gain.csv")
    missing = paired.loc[(paired["condition"] == "missing_edge") & paired["graph"].isin(["chain", "star"])]
    assert len(missing) == 2
    assert not missing["structurally_identifiable"].any()
    assert not missing["recovery_eligible"].any()
    episodes = pd.read_csv(OUTPUT / "episodes.csv")
    gauge = episodes.loc[
        (episodes["condition"] == "missing_edge")
        & episodes["graph"].isin(["chain", "star"])
        & (episodes["method"] == "graph_ls")
    ]
    assert len(gauge) == 400
    assert set(gauge["recovery_status"]) == {"least_squares_gauge"}
