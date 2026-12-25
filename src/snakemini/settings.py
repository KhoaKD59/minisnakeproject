"""Central immutable configuration models for Snakemini Studio."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SpeedPreset:
    """Display playback speed preset decoupled from simulation step timing."""

    label: str
    tag: str
    fps: int


@dataclass(frozen=True, slots=True)
class ArenaSettings:
    """Grid dimensions, simulation rules, and playback speed options."""

    cols: int = 20
    rows: int = 20
    tile_px: int = 32
    initial_pos: tuple[int, int] = (10, 10)
    initial_length: int = 3
    apple_ttl: float = 3.0
    min_apples: int = 2
    max_apples: int = 3
    base_sim_hz: int = 15
    arrival_eps: float = 1e-9
    speed_presets: tuple[SpeedPreset, ...] = (
        SpeedPreset("0.5x", "Slow", 8),
        SpeedPreset("1.0x", "Normal", 15),
        SpeedPreset("2.0x", "Fast", 30),
        SpeedPreset("4.0x", "Ultra", 60),
        SpeedPreset("MAX", "Turbo", 140),
    )
    default_speed_idx: int = 1

    @property
    def step_dt(self) -> float:
        """Fixed simulation clock delta per tick in seconds."""
        return 1.0 / self.base_sim_hz

    @property
    def capacity(self) -> int:
        """Total number of tiles on the arena grid."""
        return self.cols * self.rows

    @property
    def board_px(self) -> tuple[int, int]:
        """Board surface dimensions ``(width, height)`` in pixels."""
        return (self.cols * self.tile_px, self.rows * self.tile_px)
