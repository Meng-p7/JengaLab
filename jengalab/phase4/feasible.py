"""Exact noiseless feasible-set bounds for max/min friction observations."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class FeasibleBounds:
    nodes: tuple[int, ...]
    lower: dict[int, float]
    upper: dict[int, float | None]
    point_identified: dict[int, bool]
    feasible: bool
    n_assignments: int
    rule: str


def _max_bounds(
    nodes: Iterable[int],
    edges: Iterable[tuple[int, int, float]],
    anchors: dict[int, float],
) -> FeasibleBounds:
    node_list = tuple(sorted(set(nodes)))
    index = {node: position for position, node in enumerate(node_list)}
    edge_list = []
    incident: dict[int, list[float]] = {node: [] for node in node_list}
    for left, right, ratio in edges:
        if left not in index or right not in index or left == right:
            raise ValueError("invalid edge")
        if not np.isfinite(ratio) or ratio <= 0:
            raise ValueError("ratios must be finite and positive")
        edge_list.append((left, right, float(ratio)))
        incident[left].append(float(ratio))
        incident[right].append(float(ratio))
    for node, value in anchors.items():
        if node not in index or not np.isfinite(value) or value <= 0:
            raise ValueError("invalid anchor")
    if len(edge_list) > 20:
        raise ValueError("exact enumeration supports at most 20 edges")
    upper = {node: min(incident[node]) if incident[node] else None for node in node_list}
    for node, value in anchors.items():
        if upper[node] is not None and value > upper[node] + 1e-12:
            return FeasibleBounds(node_list, {}, {}, {}, False, 0, "max")
        upper[node] = value

    feasible_values: dict[int, list[float]] = {node: [] for node in node_list}
    n_feasible = 0
    for choices in product((0, 1), repeat=len(edge_list)):
        fixed = dict(anchors)
        ok = True
        for (left, right, ratio), choice in zip(edge_list, choices):
            endpoint = left if choice == 0 else right
            if endpoint in fixed and abs(fixed[endpoint] - ratio) > 1e-10:
                ok = False
                break
            fixed[endpoint] = ratio
        if not ok:
            continue
        for node, value in fixed.items():
            if upper[node] is not None and value > upper[node] + 1e-10:
                ok = False
                break
        if not ok:
            continue
        n_feasible += 1
        for node in node_list:
            if node in fixed:
                feasible_values[node].append(float(fixed[node]))
            else:
                bound = upper[node]
                if bound is None:
                    feasible_values[node].append(0.0)
                    feasible_values[node].append(float("inf"))
                else:
                    feasible_values[node].append(0.0)
                    feasible_values[node].append(float(bound))
    if not n_feasible:
        return FeasibleBounds(node_list, {}, {}, {}, False, 0, "max")
    lower = {node: min(values) for node, values in feasible_values.items()}
    sharp_upper = {node: max(values) for node, values in feasible_values.items()}
    point = {
        node: bool(np.isfinite(lower[node]) and np.isfinite(sharp_upper[node]) and abs(sharp_upper[node] - lower[node]) < 1e-10)
        for node in node_list
    }
    return FeasibleBounds(node_list, lower, sharp_upper, point, True, n_feasible, "max")


def max_min_feasible_bounds(
    nodes: Iterable[int],
    edges: Iterable[tuple[int, int, float]],
    rule: str,
    anchors: dict[int, float] | None = None,
) -> FeasibleBounds:
    anchors = dict(anchors or {})
    if rule == "max":
        return _max_bounds(nodes, edges, anchors)
    if rule == "min":
        node_list = tuple(sorted(set(nodes)))
        reciprocal_edges = [(left, right, 1.0 / ratio) for left, right, ratio in edges]
        reciprocal_anchors = {node: 1.0 / value for node, value in anchors.items()}
        result = _max_bounds(node_list, reciprocal_edges, reciprocal_anchors)
        if not result.feasible:
            return FeasibleBounds(node_list, {}, {}, {}, False, 0, "min")
        lower = {
            node: (0.0 if result.upper[node] is None or np.isinf(result.upper[node]) else 1.0 / result.upper[node])
            for node in node_list
        }
        upper = {
            node: (None if result.lower[node] <= 0.0 else 1.0 / result.lower[node])
            for node in node_list
        }
        point = result.point_identified
        return FeasibleBounds(node_list, lower, upper, point, True, result.n_assignments, "min")
    raise ValueError("rule must be 'max' or 'min'")
