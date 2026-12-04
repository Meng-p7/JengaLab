from __future__ import annotations

import numpy as np
import pytest

from jengalab.phase4.feasible import max_min_feasible_bounds
from jengalab.phase4.graph_identifiability import (
    geometric_graph_recover,
    geometric_graph_recover_multi_anchor,
)


def test_max_star_does_not_identify_hidden_strict_maximum():
    nodes = [1, 2, 3, 4]
    edges = [(1, 2, 1.0), (1, 3, 1.0), (1, 4, 1.0)]
    result = max_min_feasible_bounds(nodes, edges, "max")
    assert result.feasible
    assert not result.point_identified[1]
    assert result.lower[1] == 0.0
    assert result.upper[1] == 1.0


def test_max_star_anchor_can_identify_center():
    nodes = [1, 2, 3, 4]
    edges = [(1, 2, 1.0), (1, 3, 1.0), (1, 4, 1.0)]
    result = max_min_feasible_bounds(nodes, edges, "max", {2: 0.1})
    assert result.feasible
    assert result.point_identified[1]
    assert result.lower[1] == result.upper[1] == 1.0
    assert result.point_identified[2]


def test_min_is_reciprocal_of_max():
    nodes = [1, 2, 3]
    edges = [(1, 2, 0.2), (2, 3, 0.2), (1, 3, 0.2)]
    result = max_min_feasible_bounds(nodes, edges, "min", {1: 0.2})
    assert result.feasible
    assert result.point_identified[1]
    assert result.lower[1] == pytest.approx(0.2)


def test_contradictory_duplicate_edges_are_structurally_but_not_data_identifiable():
    nodes = [1, 2]
    edges = [(1, 2, 1.0), (1, 2, 2.0)]
    single = geometric_graph_recover(nodes, edges, anchor_node=1, anchor_friction=0.5)
    multi = geometric_graph_recover_multi_anchor(nodes, edges, {1: 0.5})
    assert single.structurally_identifiable
    assert not single.data_consistent
    assert single.identifiable
    assert single.estimate_status == "least_squares_inconsistent"
    assert multi.structurally_identifiable == single.structurally_identifiable
    assert multi.data_consistent == single.data_consistent


def test_two_disconnected_triangles_need_no_anchors():
    nodes = [1, 2, 3, 4, 5, 6]
    truth = {1: 0.2, 2: 0.5, 3: 0.8, 4: 0.3, 5: 0.6, 6: 0.9}
    edges = []
    for triangle in ((1, 2, 3), (4, 5, 6)):
        for left, right in ((triangle[0], triangle[1]), (triangle[1], triangle[2]), (triangle[0], triangle[2])):
            edges.append((left, right, float(np.sqrt(truth[left] * truth[right]))))
    result = geometric_graph_recover(nodes, edges)
    assert not result.connected
    assert result.structurally_identifiable
    assert result.data_consistent
    assert result.identifiable
    for node in nodes:
        assert np.isclose(result.friction[node], truth[node])


def test_mixed_components_need_anchor_only_for_bipartite_component():
    nodes = [1, 2, 3, 4, 5]
    truth = {1: 0.2, 2: 0.5, 3: 0.8, 4: 0.3, 5: 0.6}
    edges = [
        (1, 2, float(np.sqrt(truth[1] * truth[2]))),
        (2, 3, float(np.sqrt(truth[2] * truth[3]))),
        (1, 3, float(np.sqrt(truth[1] * truth[3]))),
        (4, 5, float(np.sqrt(truth[4] * truth[5]))),
    ]
    result = geometric_graph_recover_multi_anchor(nodes, edges, {4: truth[4]})
    assert result.identifiable
    for node in nodes:
        assert np.isclose(result.friction[node], truth[node])


def test_non_finite_anchor_is_rejected():
    with pytest.raises(ValueError, match="finite"):
        geometric_graph_recover([1, 2], [(1, 2, 0.5)], anchor_node=1, anchor_friction=float("nan"))


def test_overflow_returns_non_finite_status():
    result = geometric_graph_recover([1, 2], [(1, 2, 1e308)], anchor_node=1, anchor_friction=0.5)
    assert result.estimate_status == "non_finite"
    assert result.friction == {}


def test_single_isolated_node_requires_anchor():
    unanchored = geometric_graph_recover([1], [])
    anchored = geometric_graph_recover([1], [], anchor_node=1, anchor_friction=0.5)
    assert not unanchored.identifiable
    assert anchored.identifiable
    assert anchored.friction[1] == 0.5
