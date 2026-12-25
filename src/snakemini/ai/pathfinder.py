"""Grid graph search (A* and BFS flood-fill) for Snakemini."""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Sequence

from ..domain.types import Coord

CARDINALS: tuple[Coord, ...] = ((0, -1), (0, 1), (-1, 0), (1, 0))


def manhattan(a: Coord, b: Coord) -> int:
    """Return Manhattan distance between two grid coordinates."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class GridGraph:
    """Bounded 4-neighbor grid queries with closed-set A* and BFS flood-fill."""

    def __init__(self, cols: int, rows: int) -> None:
        self.cols: int = cols
        self.rows: int = rows

    def in_bounds(self, cell: Coord) -> bool:
        """Return True if ``cell`` lies inside the grid."""
        x, y = cell
        return 0 <= x < self.cols and 0 <= y < self.rows

    def neighbors(self, cell: Coord, blocked: set[Coord]) -> list[Coord]:
        """Return valid orthogonal neighbors of ``cell`` outside ``blocked``."""
        x, y = cell
        result: list[Coord] = []
        for dx, dy in CARDINALS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.cols and 0 <= ny < self.rows and (nx, ny) not in blocked:
                result.append((nx, ny))
        return result

    def shortest_path(
        self, start: Coord, goal: Coord, blocked: set[Coord]
    ) -> list[Coord] | None:
        """Return a shortest path from ``start`` to ``goal`` avoiding ``blocked``."""
        if start == goal:
            return [start]

        start_h = manhattan(start, goal)
        heap: list[tuple[int, int, int, Coord]] = [(start_h, start_h, 0, start)]
        closed: set[Coord] = set()
        came_from: dict[Coord, Coord] = {}
        g_score: dict[Coord, int] = {start: 0}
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
            for nb in self.neighbors(cur, blocked):
                if nb in closed:
                    continue
                tentative_g = cur_g + 1
                if nb in g_score and tentative_g >= g_score[nb]:
                    continue
                came_from[nb] = cur
                g_score[nb] = tentative_g
                h = manhattan(nb, goal)
                tie += 1
                heapq.heappush(heap, (tentative_g + h, h, tie, nb))
        return None

    def flood_region(self, origin: Coord, blocked: set[Coord]) -> set[Coord]:
        """Return all cells connected to ``origin`` without crossing ``blocked``."""
        visited: set[Coord] = {origin}
        queue: deque[Coord] = deque([origin])
        while queue:
            cur = queue.popleft()
            for nb in self.neighbors(cur, blocked):
                if nb not in visited:
                    visited.add(nb)
                    queue.append(nb)
        return visited

    def count_reachable_empty(
        self, origin: Coord, serpent_segments: Sequence[Coord]
    ) -> int:
        """Count true empty tiles reachable from ``origin`` (excluding serpent body)."""
        blocked = set(list(serpent_segments)[:-1])
        region = self.flood_region(origin, blocked)
        return len(region - set(serpent_segments))
