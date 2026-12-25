"""Core domain types, states, and move plan structures."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Coord = tuple[int, int]


class EngineMode(Enum):
    """Selectable autonomous navigation strategy."""

    TOPOLOGICAL = "Topological A*"
    FREEFORM = "Freeform A*"


class TacticalStage(Enum):
    """Adaptive progression stage based on board occupancy."""

    SPRINT = "Sprint"
    CRUISE = "Cruise"
    SWEEP = "Endgame Sweep"


class IntentKind(Enum):
    """High-level intent of a chosen move."""

    HARVEST = "Harvest"
    COIL = "Coil"
    SCAVENGE = "Scavenge"
    HALT = "Halt"


@dataclass(frozen=True, slots=True)
class MovePlan:
    """Single-tick decision and telemetry snapshot returned by the navigator."""

    next_cell: Coord | None
    route: tuple[Coord, ...]
    intent: IntentKind
    stage: TacticalStage
    summary: str
    reachable_empty: int
    tail_steps: int
