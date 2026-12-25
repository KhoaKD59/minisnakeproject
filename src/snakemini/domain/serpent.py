"""Simulation clock and serpent body state."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .types import Coord


@dataclass(slots=True)
class SimClock:
    """Pause-safe deterministic simulation clock."""

    now: float = 0.0

    def advance(self, dt: float) -> None:
        """Advance the clock by ``dt`` simulation seconds."""
        self.now += dt

    def reset(self) -> None:
        """Reset simulation time back to zero."""
        self.now = 0.0

    def __call__(self) -> float:
        """Return the current simulation timestamp."""
        return self.now


class Serpent:
    """Ordered serpent segments, heading tracking, and growth semantics."""

    def __init__(self, segments: Iterable[Coord]) -> None:
        self.segments: deque[Coord] = deque(segments)
        if len(self.segments) >= 2:
            self.heading: Coord = (
                self.segments[0][0] - self.segments[1][0],
                self.segments[0][1] - self.segments[1][1],
            )
        else:
            self.heading = (1, 0)
        self.intact: bool = True

    @classmethod
    def from_spawn(
        cls,
        head: Coord,
        length: int = 3,
        order_hint: Sequence[Coord] | None = None,
    ) -> Serpent:
        """Create a serpent at ``head``, aligned along ``order_hint`` if provided."""
        if order_hint is not None and head in order_hint:
            idx = order_hint.index(head)
            cycle_len = len(order_hint)
            segments = [order_hint[(idx - offset) % cycle_len] for offset in range(length)]
            return cls(segments)
        segments = [(head[0] - offset, head[1]) for offset in range(length)]
        return cls(segments)

    @property
    def head(self) -> Coord:
        """Return the current head cell."""
        return self.segments[0]

    @property
    def tail(self) -> Coord:
        """Return the current tail cell."""
        return self.segments[-1]

    @property
    def neck(self) -> Coord | None:
        """Return the segment immediately behind the head, if present."""
        return self.segments[1] if len(self.segments) >= 2 else None

    @property
    def length(self) -> int:
        """Return total number of body segments."""
        return len(self.segments)

    @property
    def occupied_without_tail(self) -> set[Coord]:
        """Return cells blocked on a non-eating step (tail vacates)."""
        return set(list(self.segments)[:-1])

    @property
    def occupied_all(self) -> set[Coord]:
        """Return all cells currently occupied by the serpent."""
        return set(self.segments)

    def step(self, target: Coord, grow: bool = False) -> None:
        """Advance head to ``target`` and pop tail unless ``grow`` is True."""
        self.heading = (target[0] - self.head[0], target[1] - self.head[1])
        self.segments.appendleft(target)
        if not grow:
            self.segments.pop()
