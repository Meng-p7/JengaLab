"""Exhaustively validate componentwise geometric graph identifiability."""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jengalab.phase4.graph_identifiability import geometric_graph_recover_multi_anchor


def components_and_bipartite(nodes: list[int], edges: list[tuple[int, int]]) -> list[tuple[set[int], bool]]:
    adjacency = {node: set() for node in nodes}
    for left, right in edges:
        adjacency[left].add(right)
        adjacency[right].add(left)
    unseen = set(nodes)
    result = []
    while unseen:
        start = min(unseen)
        component = set()
        color = {start: 0}
        stack = [start]
        bipartite = True
        while stack:
            node = stack.pop()
            if node in component:
                continue
            component.add(node)
            for neighbor in adjacency[node]:
                if neighbor not in color:
                    color[neighbor] = 1 - color[node]
                    stack.append(neighbor)
                elif color[neighbor] == color[node]:
                    bipartite = False
        unseen -= component
        result.append((component, bipartite))
    return result


def main() -> int:
    rows = []
    mismatch = 0
    for n in (3, 4, 5, 6):
        nodes = list(range(n))
        possible_edges = list(itertools.combinations(nodes, 2))
        for mask in range(1 << len(possible_edges)):
            edges = [edge for index, edge in enumerate(possible_edges) if mask & (1 << index)]
            if not edges:
                continue
            truth = {node: float(0.2 + 0.15 * node) for node in nodes}
            ratios = [(left, right, float(np.sqrt(truth[left] * truth[right]))) for left, right in edges]
            components = components_and_bipartite(nodes, edges)
            expected_no_anchor = all(not bipartite for _, bipartite in components)
            anchors = {min(component): truth[min(component)] for component, bipartite in components if bipartite}
            expected_with_anchors = True
            no_anchor = geometric_graph_recover_multi_anchor(nodes, ratios, {})
            with_anchors = geometric_graph_recover_multi_anchor(nodes, ratios, anchors)
            insufficient = geometric_graph_recover_multi_anchor(nodes, ratios, {min(nodes): truth[min(nodes)]})
            expected_insufficient = any(bipartite and min(nodes) not in component for component, bipartite in components)
            if no_anchor.identifiable != expected_no_anchor:
                mismatch += 1
            if with_anchors.identifiable != expected_with_anchors:
                mismatch += 1
            if insufficient.identifiable != (not expected_insufficient):
                mismatch += 1
            rows.append(
                {
                    "n_nodes": n,
                    "edge_mask": mask,
                    "n_edges": len(edges),
                    "n_components": len(components),
                    "expected_no_anchor": expected_no_anchor,
                    "recovered_no_anchor": no_anchor.identifiable,
                    "expected_with_component_anchors": expected_with_anchors,
                    "recovered_with_component_anchors": with_anchors.identifiable,
                    "expected_single_anchor_sufficient": not expected_insufficient,
                    "recovered_single_anchor": insufficient.identifiable,
                    "rank": no_anchor.rank,
                }
            )
    output = ROOT / "results" / "phase4_graph_enumeration_componentwise.jsonl"
    output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    print(json.dumps({"graphs": len(rows), "mismatches": mismatch, "output": str(output)}, indent=2))
    return 0 if mismatch == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
