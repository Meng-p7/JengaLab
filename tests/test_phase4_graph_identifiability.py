from __future__ import annotations

import numpy as np

from jengalab.phase4.graph_identifiability import (
    geometric_graph_recover,
    geometric_graph_recover_multi_anchor,
)


def test_connected_graph_with_anchor_recovers_exact_frictions():
    truth = {1: 0.2, 2: 0.5, 3: 0.8}
    edges = [
        (1, 2, np.sqrt(truth[1] * truth[2])),
        (2, 3, np.sqrt(truth[2] * truth[3])),
    ]
    result = geometric_graph_recover(truth, edges, anchor_node=1, anchor_friction=truth[1])
    assert result.connected
    assert result.anchored
    assert result.rank == 2
    for node in truth:
        assert np.isclose(result.friction[node], truth[node])


def test_disconnected_graph_is_rank_deficient():
    truth = {1: 0.2, 2: 0.5, 3: 0.8}
    edges = [(1, 2, np.sqrt(truth[1] * truth[2]))]
    result = geometric_graph_recover(truth, edges, anchor_node=1, anchor_friction=truth[1])
    assert not result.connected
    assert result.rank == 1


def test_noisy_edges_recover_with_small_error():
    truth = {1: 0.2, 2: 0.5, 3: 0.8}
    rng = np.random.default_rng(1)
    edges = []
    for left, right in [(1, 2), (2, 3), (1, 3)]:
        ratio = np.sqrt(truth[left] * truth[right]) * float(rng.normal(1.0, 0.01))
        edges.append((left, right, ratio))
    result = geometric_graph_recover(truth, edges, anchor_node=1, anchor_friction=truth[1])
    assert max(abs(result.friction[node] - truth[node]) for node in truth) < 0.03


def test_unanchored_bipartite_graph_is_not_unique():
    truth = {1: 0.2, 2: 0.5, 3: 0.8}
    edges = [
        (1, 2, np.sqrt(truth[1] * truth[2])),
        (2, 3, np.sqrt(truth[2] * truth[3])),
    ]
    result = geometric_graph_recover(truth, edges)
    assert result.connected
    assert not result.anchored
    assert not result.identifiable
    assert result.residual < 1e-10
    for left, right, ratio in edges:
        assert np.isclose(np.sqrt(result.friction[left] * result.friction[right]), ratio)


def test_unanchored_triangle_is_identifiable():
    truth = {1: 0.2, 2: 0.5, 3: 0.8}
    edges = [
        (1, 2, np.sqrt(truth[1] * truth[2])),
        (2, 3, np.sqrt(truth[2] * truth[3])),
        (1, 3, np.sqrt(truth[1] * truth[3])),
    ]
    result = geometric_graph_recover(truth, edges)
    assert result.connected
    assert result.identifiable
    for node in truth:
        assert np.isclose(result.friction[node], truth[node])


def test_disconnected_graph_with_one_anchor_per_component_is_identifiable():
    truth = {1: 0.2, 2: 0.5, 3: 0.7, 4: 0.9}
    edges = [
        (1, 2, np.sqrt(truth[1] * truth[2])),
        (3, 4, np.sqrt(truth[3] * truth[4])),
    ]
    result = geometric_graph_recover_multi_anchor(truth, edges, {1: truth[1], 3: truth[3]})
    assert not result.connected
    assert result.identifiable
    for node in truth:
        assert np.isclose(result.friction[node], truth[node])
