"""Sanitized Phase-2 observations with no hidden material parameters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


def _readonly(array: np.ndarray) -> np.ndarray:
    result = np.array(array, dtype=float, copy=True)
    result.setflags(write=False)
    return result


@dataclass(frozen=True)
class BlockObservation:
    block_id: int
    layer: int
    slot: int
    position: np.ndarray
    quaternion: np.ndarray
    linear_velocity: np.ndarray
    angular_velocity: np.ndarray

    def __post_init__(self) -> None:
        for name in ("position", "quaternion", "linear_velocity", "angular_velocity"):
            object.__setattr__(self, name, _readonly(getattr(self, name)))


@dataclass(frozen=True)
class ContactObservation:
    block_a: int
    block_b: int
    normal_force: float
    tangent_force: float
    position: np.ndarray

    def __post_init__(self) -> None:
        object.__setattr__(self, "position", _readonly(self.position))


@dataclass(frozen=True)
class ProbeResult:
    block_id: int
    direction: int
    peak_force: float
    duration: float
    slip_force: float | None
    max_target_displacement: float
    max_friction_ratio: float
    aborted: bool
    collapse: bool


@dataclass(frozen=True)
class Observation:
    time_s: float
    blocks: tuple[BlockObservation, ...]
    contacts: tuple[ContactObservation, ...]
    last_probe: ProbeResult | None
    extracted: tuple[int, ...]
    done: bool
    public_prior: dict[str, Any] = field(default_factory=dict)

    def block(self, block_id: int) -> BlockObservation:
        for block in self.blocks:
            if block.block_id == block_id:
                return block
        raise KeyError(f"Unknown block id: {block_id}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "time_s": self.time_s,
            "blocks": [
                {
                    "block_id": block.block_id,
                    "layer": block.layer,
                    "slot": block.slot,
                    "position": block.position.tolist(),
                    "quaternion": block.quaternion.tolist(),
                    "linear_velocity": block.linear_velocity.tolist(),
                    "angular_velocity": block.angular_velocity.tolist(),
                }
                for block in self.blocks
            ],
            "contacts": [
                {
                    "block_a": contact.block_a,
                    "block_b": contact.block_b,
                    "normal_force": contact.normal_force,
                    "tangent_force": contact.tangent_force,
                    "position": contact.position.tolist(),
                }
                for contact in self.contacts
            ],
            "last_probe": None if self.last_probe is None else self.last_probe.__dict__,
            "extracted": list(self.extracted),
            "done": self.done,
            "public_prior": self.public_prior,
        }
