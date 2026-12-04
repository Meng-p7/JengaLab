"""Graph-level friction identifiability under MuJoCo mixing rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class GraphRecovery:
    nodes: tuple[int, ...]
    friction: dict[int, float]
    connected: bool
    anchored: bool
    structurally_identifiable: bool
    data_consistent: bool
    estimate_status: str
    rank: int
    free_rank: int
    condition_number: float | None
    residual: float | None

    @property
    def identifiable(self) -> bool:
        return bool(self.structurally_identifiable)


def _components(nodes: tuple[int, ...], edges: list[tuple[int, int, float]]) -> list[set[int]]:
    adjacency = {node: set() for node in nodes}
    for left, right, _ in edges:
        adjacency[left].add(right)
        adjacency[right].add(left)
    components = []
    unseen = set(nodes)
    while unseen:
        start = min(unseen)
        component = set()
        stack = [start]
        while stack:
            node = stack.pop()
            if node in component:
                continue
            component.add(node)
            stack.extend(adjacency[node] - component)
        unseen -= component
        components.append(component)
    return components


def _is_bipartite_component(component: set[int], edges: list[tuple[int, int, float]]) -> bool:
    adjacency = {node: set() for node in component}
    for left, right, _ in edges:
        if left in component and right in component:
            adjacency[left].add(right)
            adjacency[right].add(left)
    color: dict[int, int] = {}
    start = min(component)
    color[start] = 0
    stack = [start]
    while stack:
        node = stack.pop()
        for neighbor in adjacency[node]:
            if neighbor not in color:
                color[neighbor] = 1 - color[node]
                stack.append(neighbor)
            elif color[neighbor] == color[node]:
                return False
    return True


def _recover(
    nodes: Iterable[int],
    edges: Iterable[tuple[int, int, float]],
    anchors: dict[int, float],
    residual_tolerance: float = 1e-8,
) -> GraphRecovery:
    node_list = tuple(sorted(set(nodes)))
    if not node_list:
        return GraphRecovery((), {}, False, bool(anchors), False, True, "empty", 0, 0, None, 0.0)
    index = {node: position for position, node in enumerate(node_list)}
    edge_list: list[tuple[int, int, float]] = []
    for left, right, ratio in edges:
        if left not in index or right not in index or left == right:
            raise ValueError("edge references an unknown node or is a self edge")
        if not np.isfinite(ratio) or ratio <= 0:
            raise ValueError("edge ratios must be finite and positive")
        edge_list.append((left, right, float(ratio)))
    for node, value in anchors.items():
        if node not in index:
            raise ValueError("anchor references an unknown node")
        if not np.isfinite(value) or value <= 0:
            raise ValueError("anchor frictions must be finite and positive")
    if not np.isfinite(residual_tolerance) or residual_tolerance <= 0:
        raise ValueError("residual_tolerance must be finite and positive")

    components = _components(node_list, edge_list)
    structurally_identifiable = True
    for component in components:
        bipartite = _is_bipartite_component(component, edge_list)
        if bipartite and not any(node in anchors for node in component):
            structurally_identifiable = False

    matrix = np.zeros((len(edge_list), len(node_list)))
    target = np.zeros(len(edge_list))
    for row, (left, right, ratio) in enumerate(edge_list):
        matrix[row, index[left]] = 1.0
        matrix[row, index[right]] = 1.0
        target[row] = 2.0 * np.log(ratio)

    fixed = np.zeros(len(node_list))
    free_columns = []
    for node, position in index.items():
        if node in anchors:
            fixed[position] = np.log(float(anchors[node]))
        else:
            free_columns.append(position)
    adjusted = target - matrix @ fixed
    if free_columns:
        free_matrix = matrix[:, free_columns]
        solution, _, free_rank, _ = np.linalg.lstsq(free_matrix, adjusted, rcond=None)
        condition = float(np.linalg.cond(free_matrix)) if free_matrix.size else None
    else:
        solution = np.array([])
        free_rank = 0
        condition = 1.0 if len(node_list) else None
    log_friction = fixed.copy()
    for position, value in zip(free_columns, solution):
        log_friction[position] = value
    residual = float(np.linalg.norm(matrix @ log_friction - target))
    tolerance = residual_tolerance * max(1.0, float(np.linalg.norm(target)))
    data_consistent = bool(residual <= tolerance)
    full_rank = int(np.linalg.matrix_rank(matrix)) if matrix.size else 0
    finite = bool(np.isfinite(log_friction).all() and np.max(log_friction) < 700.0)
    if not finite:
        friction: dict[int, float] = {}
        status = "non_finite"
    else:
        friction = {node: float(np.exp(log_friction[position])) for node, position in index.items()}
        if structurally_identifiable:
            status = "exact" if data_consistent else "least_squares_inconsistent"
        else:
            status = "least_squares_gauge" if data_consistent else "least_squares_gauge_inconsistent"
    return GraphRecovery(
        nodes=node_list,
        friction=friction,
        connected=len(components) == 1,
        anchored=bool(anchors),
        structurally_identifiable=bool(structurally_identifiable),
        data_consistent=data_consistent,
        estimate_status=status,
        rank=full_rank,
        free_rank=int(free_rank),
        condition_number=condition,
        residual=residual,
    )


def geometric_graph_recover_multi_anchor(
    nodes: Iterable[int],
    edges: Iterable[tuple[int, int, float]],
    anchors: dict[int, float],
    residual_tolerance: float = 1e-8,
) -> GraphRecovery:
    return _recover(nodes, edges, anchors, residual_tolerance)


def geometric_graph_recover(
    nodes: Iterable[int],
    edges: Iterable[tuple[int, int, float]],
    anchor_node: int | None = None,
    anchor_friction: float | None = None,
    residual_tolerance: float = 1e-8,
) -> GraphRecovery:
    if (anchor_node is None) != (anchor_friction is None):
        raise ValueError("anchor_node and anchor_friction must be supplied together")
    anchors = {} if anchor_node is None else {int(anchor_node): float(anchor_friction)}
    return _recover(nodes, edges, anchors, residual_tolerance)
