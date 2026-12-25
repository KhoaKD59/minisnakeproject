"""Timed apple entities and spawning field manager."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from .types import Coord


@dataclass(slots=True)
class TimedApple:
    """An apple with a deterministic TTL bound to an injected clock."""

    cell: Coord
    spawned_at: float
    ttl: float
    clock: Callable[[], float]

    @property
    def time_left(self) -> float:
        """Return remaining lifetime in seconds."""
        return max(0.0, self.ttl - (self.clock() - self.spawned_at))

    @property
    def freshness(self) -> float:
        """Return remaining lifetime ratio in ``[0.0, 1.0]``."""
        return self.time_left / self.ttl if self.ttl > 0 else 0.0

    @property
    def expired(self) -> bool:
        """Return True once lifetime reaches zero (epsilon-safe)."""
        return self.time_left <= 1e-9


class AppleField:
    """Manage active apples on the arena without overlapping occupied tiles."""

    def __init__(
        self,
        cols: int,
        rows: int,
        min_apples: int,
        max_apples: int,
        ttl: float,
        clock: Callable[[], float],
    ) -> None:
        self.cols: int = cols
        self.rows: int = rows
        self.min_apples: int = min_apples
        self.max_apples: int = max_apples
        self.ttl: float = ttl
        self.clock: Callable[[], float] = clock
        self.quota: int = random.randint(self.min_apples, self.max_apples)
        self.items: list[TimedApple] = []

    def cell_map(self) -> dict[Coord, TimedApple]:
        """Return mapping from coordinate to active ``TimedApple``."""
        return {apple.cell: apple for apple in self.items}

    def positions(self) -> set[Coord]:
        """Return set of coordinates currently holding apples."""
        return {apple.cell for apple in self.items}

    def prune_expired(self) -> None:
        """Discard any apples whose TTL has expired."""
        self.items = [apple for apple in self.items if not apple.expired]

    def replenish(self, blocked: set[Coord]) -> None:
        """Prune expired apples and spawn replacements up to ``quota``."""
        self.prune_expired()
        needed = self.quota - len(self.items)
        if needed <= 0:
            return

        occupied = blocked | self.positions()
        free = [
            (x, y)
            for x in range(self.cols)
            for y in range(self.rows)
            if (x, y) not in occupied
        ]
        if not free:
            return

        now = self.clock()
        for cell in random.sample(free, min(needed, len(free))):
            self.items.append(
                TimedApple(cell=cell, spawned_at=now, ttl=self.ttl, clock=self.clock)
            )

    def consume(self, cell: Coord) -> bool:
        """Consume apple at ``cell`` if present and reroll the next quota."""
        for index, apple in enumerate(self.items):
            if apple.cell == cell:
                self.items.pop(index)
                self.quota = random.randint(self.min_apples, self.max_apples)
                return True
        return False

    def reset(self, blocked: set[Coord]) -> None:
        """Clear active apples, reroll quota, and populate the board."""
        self.items.clear()
        self.quota = random.randint(self.min_apples, self.max_apples)
        self.replenish(blocked)
