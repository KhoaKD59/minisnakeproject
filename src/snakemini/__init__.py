"""Snakemini — Dual-Engine Autonomous Snake AI & Studio UI."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .ai import DualEngineNavigator, GridGraph, SerpentineCycle, manhattan
from .domain import (
    AppleField,
    Coord,
    EngineMode,
    IntentKind,
    MovePlan,
    Serpent,
    SimClock,
    TacticalStage,
    TimedApple,
)
from .engine import ArenaSession, Telemetry
from .settings import ArenaSettings, SpeedPreset

if TYPE_CHECKING:
    from .ui import ArenaApp

__all__ = [
    "AppleField",
    "ArenaApp",
    "ArenaSession",
    "ArenaSettings",
    "Coord",
    "DualEngineNavigator",
    "EngineMode",
    "GridGraph",
    "IntentKind",
    "MovePlan",
    "Serpent",
    "SerpentineCycle",
    "SimClock",
    "SpeedPreset",
    "TacticalStage",
    "Telemetry",
    "TimedApple",
    "manhattan",
]


def __getattr__(name: str):
    """Lazily import Pygame UI only when ``ArenaApp`` is requested."""
    if name == "ArenaApp":
        from .ui import ArenaApp

        return ArenaApp
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
