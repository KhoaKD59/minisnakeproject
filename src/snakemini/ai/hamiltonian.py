"""Hamiltonian serpentine cycle and safe chord-shortcut pathfinding."""

from __future__ import annotations

import heapq
from collections.abc import Sequence
from itertools import islice

from ..domain.types import Coord
from .pathfinder import GridGraph, manhattan


class SerpentineCycle:
    """Closed Hamiltonian cycle covering an even-area grid with shortcut A*."""

    def __init__(self, cols: int, rows: int) -> None:
        if cols < 2 or rows < 2 or (cols * rows) % 2 != 0:
            raise ValueError(
                f"Hamiltonian cycle requires cols >= 2, rows >= 2, even area; got {cols}x{rows}"
            )
        self.cols: int = cols
        self.rows: int = rows
        self.order: tuple[Coord, ...] = self._build_order(cols, rows)
        self.index_of: dict[Coord, int] = {
            cell: idx for idx, cell in enumerate(self.order)
        }
        self.size: int = len(self.order)

    @staticmethod
    def _build_order(cols: int, rows: int) -> tuple[Coord, ...]:
        cells: list[Coord] = []
        if cols % 2 == 0:
            cells.extend((x, 0) for x in range(cols))
            for x in range(cols - 1, -1, -1):
                col_step = cols - 1 - x
                ys = range(1, rows) if col_step % 2 == 0 else range(rows - 1, 0, -1)
                cells.extend((x, y) for y in ys)
        else:
            cells.extend((0, y) for y in range(rows))
            for y in range(rows - 1, -1, -1):
                row_step = rows - 1 - y
                xs = range(1, cols) if row_step % 2 == 0 else range(cols - 1, 0, -1)
                cells.extend((x, y) for x in xs)
        return tuple(cells)

    def cyclic_distance(self, a: Coord, b: Coord) -> int:
        """Return forward cyclic steps from ``a`` to ``b`` along the Hamiltonian ring."""
        return (self.index_of[b] - self.index_of[a]) % self.size

    def next_in_cycle(self, cell: Coord) -> Coord:
        """Return the immediate successor of ``cell`` along the cycle."""
        return self.order[(self.index_of[cell] + 1) % self.size]

    def is_serpent_ordered(self, segments: Sequence[Coord]) -> bool:
        """Return True iff serpent segments appear strictly monotonically along the ring."""
        if len(segments) <= 1:
            return True
        tail = segments[-1]
        if tail not in self.index_of:
            return False
        prev_arc = 0
        for seg in islice(reversed(segments), 1, None):
            if seg not in self.index_of:
                return False
            arc = self.cyclic_distance(tail, seg)
            if arc <= prev_arc:
                return False
            prev_arc = arc
        return True

    def chord_shortcut_path(
        self,
        head: Coord,
        tail: Coord,
        goal: Coord,
        max_skip: int,
        graph: GridGraph,
    ) -> list[Coord] | None:
        """Find a shortest monotonic forward chord path to ``goal`` within ``max_skip``."""
        avail_arc = self.cyclic_distance(head, tail)
        goal_arc = self.cyclic_distance(head, goal)
        if goal_arc <= 0 or goal_arc >= avail_arc:
            return None

        start_h = manhattan(head, goal)
        heap: list[tuple[int, int, int, Coord]] = [(start_h, start_h, 0, head)]
        closed: set[Coord] = set()
        came_from: dict[Coord, Coord] = {}
        g_score: dict[Coord, int] = {head: 0}
        tie = 0

        while heap:
            _, _, _, cur = heapq.heappop(heap)
            if cur in closed:
                continue
            if cur == goal:
                path = [cur]
                while cur in came_from:
                    cur = came_from[cur]
                    path.append(cur)
                path.reverse()
                return path

            closed.add(cur)
            cur_g = g_score[cur]
            cur_arc = self.cyclic_distance(head, cur)
            used_skip = cur_arc - cur_g

            for nb in graph.neighbors(cur, set()):
                if nb in closed:
                    continue
                nb_arc = self.cyclic_distance(head, nb)
                jump = nb_arc - cur_arc
                if jump <= 0 or nb_arc > goal_arc:
                    continue
                if used_skip + (jump - 1) > max_skip:
                    continue

                ng = cur_g + 1
                if nb in g_score and ng >= g_score[nb]:
                    continue
                came_from[nb] = cur
                g_score[nb] = ng
                h = manhattan(nb, goal)
                tie += 1
                heapq.heappush(heap, (ng + h, h, tie, nb))
        return None
