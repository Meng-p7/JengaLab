"""Causal online saturation detectors for contact-force traces."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np

from jengalab.phase4.contact_trace import ContactTracePoint


DETECTORS = ("speed", "stable5", "stable10", "plateau5")


@dataclass
class DetectorResult:
    selected_max: dict[int, float] = field(default_factory=dict)
    selected_count: dict[int, int] = field(default_factory=dict)
    point_count: dict[int, int] = field(default_factory=dict)

    def update(self, neighbor: int, ratio: float) -> None:
        self.point_count[neighbor] = self.point_count.get(neighbor, 0) + 1
        self.selected_max[neighbor] = max(self.selected_max.get(neighbor, -np.inf), float(ratio))
        self.selected_count[neighbor] = self.selected_count.get(neighbor, 0) + 1

    def as_dict(self) -> dict:
        return {
            "selected_max": {str(key): float(value) for key, value in sorted(self.selected_max.items())},
            "selected_count": {str(key): int(value) for key, value in sorted(self.selected_count.items())},
            "point_count": {str(key): int(value) for key, value in sorted(self.point_count.items())},
        }


def _rolling_cv(values: deque[float]) -> float:
    array = np.asarray(values, dtype=float)
    mean = float(array.mean())
    if mean <= 1e-12:
        return float("inf")
    return float(array.std() / mean)


def detect_saturation(
    traces: Iterable[ContactTracePoint],
    slip_speed_threshold: float = 1e-5,
    stability_cv: float = 0.01,
    plateau_tolerance: float = 1e-3,
) -> dict[str, DetectorResult]:
    results = {name: DetectorResult() for name in DETECTORS}
    windows5: dict[int, deque[float]] = {}
    windows10: dict[int, deque[float]] = {}
    for point in traces:
        if point.slip_speed < slip_speed_threshold:
            continue
        neighbor = int(point.other_block)
        ratio = float(point.cone_ratio)
        window5 = windows5.setdefault(neighbor, deque(maxlen=5))
        window10 = windows10.setdefault(neighbor, deque(maxlen=10))
        window5.append(ratio)
        window10.append(ratio)
        results["speed"].update(neighbor, ratio)
        if len(window5) >= 5 and _rolling_cv(window5) <= stability_cv:
            results["stable5"].update(neighbor, ratio)
        if len(window10) >= 10 and _rolling_cv(window10) <= stability_cv:
            results["stable10"].update(neighbor, ratio)
        if len(window5) >= 5 and max(window5) - min(window5) <= plateau_tolerance:
            results["plateau5"].update(neighbor, ratio)
    return results
