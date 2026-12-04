"""High-level actions available to Phase-2 policies."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProbeAction:
    block_id: int
    direction: int
    peak_force: float
    duration: float


@dataclass(frozen=True)
class ExtractAction:
    block_id: int
    direction: int
    target_speed: float
    lift_fraction: float
    max_force: float


@dataclass(frozen=True)
class RetreatAction:
    pass


@dataclass(frozen=True)
class AbortAction:
    pass


Action = ProbeAction | ExtractAction | RetreatAction | AbortAction
