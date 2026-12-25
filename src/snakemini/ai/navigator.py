"""Dual-engine autonomous navigator combining Topological A* and Freeform A*."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

from ..domain.apple_spawner import TimedApple
from ..domain.serpent import Serpent
from ..domain.types import Coord, EngineMode, IntentKind, MovePlan, TacticalStage
from ..settings import ArenaSettings
from .hamiltonian import SerpentineCycle
from .pathfinder import GridGraph, manhattan


class DualEngineNavigator:
    """Autonomous pathing & survival engine supporting Topological and Freeform modes."""

    def __init__(self, settings: ArenaSettings | None = None) -> None:
        self.settings: ArenaSettings = settings or ArenaSettings()
        self.graph: GridGraph = GridGraph(self.settings.cols, self.settings.rows)
        self.cycle: SerpentineCycle | None = None
        if (
            self.settings.cols >= 2
            and self.settings.rows >= 2
            and self.settings.capacity % 2 == 0
        ):
            self.cycle = SerpentineCycle(self.settings.cols, self.settings.rows)

    def stage_for_length(self, length: int) -> TacticalStage:
        """Classify tactical stage based on board occupancy ratio."""
        cap = self.settings.capacity
        if length < int(cap * 0.20):
            return TacticalStage.SPRINT
        if length < int(cap * 0.70):
            return TacticalStage.CRUISE
        return TacticalStage.SWEEP

    def decide(
        self,
        serpent: Serpent,
        apples: Sequence[TimedApple],
        mode: EngineMode = EngineMode.TOPOLOGICAL,
        step_dt: float | None = None,
    ) -> MovePlan:
        """Select the next move according to ``mode`` and board topology."""
        dt = step_dt if step_dt is not None else self.settings.step_dt
        if (
            mode == EngineMode.TOPOLOGICAL
            and self.cycle is not None
            and self.cycle.is_serpent_ordered(serpent.segments)
        ):
            return self._decide_topological(serpent, apples, dt)
        return self._decide_freeform(serpent, apples, dt)

    def _decide_topological(
        self,
        serpent: Serpent,
        apples: Sequence[TimedApple],
        dt: float,
    ) -> MovePlan:
        assert self.cycle is not None
        cycle = self.cycle
        length = serpent.length
        capacity = self.settings.capacity
        stage = self.stage_for_length(length)
        avail_arc = cycle.cyclic_distance(serpent.head, serpent.tail)

        if length < int(capacity * 0.55):
            max_skip = avail_arc
        elif length < int(capacity * 0.825):
            max_skip = int(avail_arc * 0.65)
        elif length < int(capacity * 0.90):
            max_skip = int(avail_arc * 0.30)
        else:
            max_skip = 0

        apple_map = {apple.cell: apple for apple in apples if not apple.expired}
        best_path: list[Coord] | None = None
        best_steps = capacity + 1

        if max_skip > 0:
            for apple in apple_map.values():
                path = cycle.chord_shortcut_path(
                    serpent.head, serpent.tail, apple.cell, max_skip, self.graph
                )
                if path is None or len(path) <= 1:
                    continue
                steps = len(path) - 1
                if steps * dt <= apple.time_left + self.settings.arrival_eps:
                    if steps < best_steps:
                        best_steps = steps
                        best_path = path

        next_cycle_cell = cycle.next_in_cycle(serpent.head)
        if best_path is None and next_cycle_cell in apple_map:
            if dt <= apple_map[next_cycle_cell].time_left + self.settings.arrival_eps:
                best_path = [serpent.head, next_cycle_cell]
                best_steps = 1

        if best_path is not None:
            nxt = best_path[1]
            ate = nxt in apple_map
            post_len = length + (1 if ate else 0)
            if post_len >= capacity:
                return MovePlan(
                    next_cell=nxt,
                    route=(nxt,),
                    intent=IntentKind.HARVEST,
                    stage=stage,
                    summary=f"Final harvest ({best_steps} step{'s' if best_steps != 1 else ''})",
                    reachable_empty=0,
                    tail_steps=0,
                )
            post_tail = serpent.tail if ate else (serpent.segments[-2] if length >= 2 else nxt)
            tail_steps = cycle.cyclic_distance(nxt, post_tail)
            return MovePlan(
                next_cell=nxt,
                route=tuple(best_path[1:]),
                intent=IntentKind.HARVEST,
                stage=stage,
                summary=f"Shortcut harvest ({best_steps} step{'s' if best_steps != 1 else ''})",
                reachable_empty=capacity - post_len,
                tail_steps=tail_steps,
            )

        nxt = next_cycle_cell
        ate = nxt in apple_map
        post_len = length + (1 if ate else 0)
        if post_len >= capacity:
            return MovePlan(
                next_cell=nxt,
                route=(nxt,),
                intent=IntentKind.HARVEST,
                stage=stage,
                summary="Final cycle sweep (1 step)",
                reachable_empty=0,
                tail_steps=0,
            )

        post_tail = serpent.tail if ate else (serpent.segments[-2] if length >= 2 else nxt)
        tail_steps = cycle.cyclic_distance(nxt, post_tail)
        preview_count = min(12, max(1, tail_steps))
        preview: list[Coord] = []
        cursor = nxt
        for _ in range(preview_count):
            preview.append(cursor)
            cursor = cycle.next_in_cycle(cursor)

        return MovePlan(
            next_cell=nxt,
            route=tuple(preview),
            intent=IntentKind.COIL,
            stage=stage,
            summary=f"Topological sweep (arc {max(0, avail_arc - 1)})",
            reachable_empty=capacity - post_len,
            tail_steps=tail_steps,
        )

    def _is_path_safe(
        self,
        serpent: Serpent,
        path: Sequence[Coord],
        stage: TacticalStage,
        apple_positions: set[Coord],
    ) -> tuple[bool, int, int]:
        """Simulate walking ``path`` with intermediate growth and verify tail access."""
        if len(path) < 2:
            return False, 0, 0

        remaining_apples = set(apple_positions)
        remaining_apples.add(path[-1])

        virtual_body = deque(serpent.segments)
        for next_cell in path[1:]:
            ate_step = next_cell in remaining_apples
            step_obs = set(virtual_body) if ate_step else set(list(virtual_body)[:-1])
            if next_cell in step_obs:
                return False, 0, 0
            virtual_body.appendleft(next_cell)
            if ate_step:
                remaining_apples.discard(next_cell)
            else:
                virtual_body.pop()

        capacity = self.settings.capacity
        post_len = len(virtual_body)
        if post_len >= capacity:
            return True, 0, 0

        vh = virtual_body[0]
        vt = virtual_body[-1]
        obstacles = set(list(virtual_body)[:-1])
        tail_path = self.graph.shortest_path(vh, vt, obstacles)
        if tail_path is None:
            return False, 0, 0

        free_empty = len(self.graph.flood_region(vh, obstacles) - set(virtual_body))
        total_empty = capacity - post_len
        if stage == TacticalStage.SPRINT:
            required = min(6, total_empty)
        elif stage == TacticalStage.CRUISE:
            required = min(int(post_len * 0.60), total_empty)
        else:
            max_req = max(1, int(total_empty * 0.75))
            required = min(int(post_len * 0.75), max_req)

        return free_empty >= required, free_empty, len(tail_path) - 1

    def _find_tail_coil_move(
        self, serpent: Serpent, apple_positions: set[Coord]
    ) -> tuple[Coord | None, tuple[Coord, ...], int, int]:
        """Choose a tail-preserving move maximizing space and hole absorption."""
        neighbors = self.graph.neighbors(serpent.head, serpent.occupied_without_tail)
        capacity = self.settings.capacity
        candidates: list[tuple[int, Coord, tuple[Coord, ...], int, int]] = []

        for nb in neighbors:
            ate = nb in apple_positions
            sim_body = deque(serpent.segments)
            sim_body.appendleft(nb)
            if not ate:
                sim_body.pop()

            if len(sim_body) >= capacity:
                return nb, (nb,), 0, 0

            sim_tail = sim_body[-1]
            sim_obs = set(list(sim_body)[:-1])
            tail_path = self.graph.shortest_path(nb, sim_tail, sim_obs)
            if tail_path is None:
                continue

            free_empty = len(self.graph.flood_region(nb, sim_obs) - set(sim_body))
            tail_steps = len(tail_path) - 1
            direct_dist = manhattan(nb, sim_tail)
            food_penalty = -50 if ate else 0
            non_tail_bonus = 15 if (not ate and nb != serpent.tail) else 0
            score = (
                free_empty * 100
                + tail_steps * 10
                + direct_dist
                + food_penalty
                + non_tail_bonus
            )
            candidates.append((score, nb, tuple(tail_path), free_empty, tail_steps))

        if not candidates:
            return None, (), 0, 0
        _, move, route, free_empty, tail_steps = max(candidates, key=lambda item: item[0])
        return move, route, free_empty, tail_steps

    def _find_scavenge_move(
        self, serpent: Serpent, apple_positions: set[Coord]
    ) -> tuple[Coord | None, int]:
        """Fallback: pick neighbor maximizing reachable empty tiles."""
        neighbors = self.graph.neighbors(serpent.head, serpent.occupied_without_tail)
        if not neighbors:
            return None, 0

        capacity = self.settings.capacity
        best_move: Coord | None = None
        best_key = (-1, -1)
        best_empty = 0

        for nb in neighbors:
            ate = nb in apple_positions
            sim_body = deque(serpent.segments)
            sim_body.appendleft(nb)
            if not ate:
                sim_body.pop()
            if len(sim_body) >= capacity:
                return nb, 0
            sim_obs = set(list(sim_body)[:-1])
            free_empty = len(self.graph.flood_region(nb, sim_obs) - set(sim_body))
            key = (free_empty, 0 if ate else 1)
            if key > best_key:
                best_key = key
                best_move = nb
                best_empty = free_empty
        return best_move, best_empty

    def _decide_freeform(
        self,
        serpent: Serpent,
        apples: Sequence[TimedApple],
        dt: float,
    ) -> MovePlan:
        stage = self.stage_for_length(serpent.length)
        obstacles = serpent.occupied_without_tail
        active_apples = [apple for apple in apples if not apple.expired]
        apple_positions = {apple.cell for apple in active_apples}
        capacity = self.settings.capacity
        safe: list[dict] = []

        for apple in active_apples:
            path = self.graph.shortest_path(serpent.head, apple.cell, obstacles)
            if path is None or len(path) <= 1:
                continue
            steps = len(path) - 1
            if steps * dt > apple.time_left + self.settings.arrival_eps:
                continue

            ok, free_empty, tail_steps = self._is_path_safe(
                serpent, path, stage, apple_positions
            )
            if ok:
                eaten_along = sum(1 for cell in path[1:] if cell in apple_positions)
                safe.append(
                    {
                        "steps": steps,
                        "path": path,
                        "free_empty": free_empty,
                        "tail_steps": tail_steps,
                        "wins": serpent.length + eaten_along >= capacity,
                    }
                )

        if safe:
            if stage == TacticalStage.SPRINT:
                safe.sort(key=lambda c: (not c["wins"], c["steps"]))
            elif stage == TacticalStage.CRUISE:
                safe.sort(
                    key=lambda c: (not c["wins"], c["steps"] - c["free_empty"] * 0.1)
                )
            else:
                safe.sort(
                    key=lambda c: (not c["wins"], -c["free_empty"], c["steps"])
                )

            chosen = safe[0]
            steps = chosen["steps"]
            return MovePlan(
                next_cell=chosen["path"][1],
                route=tuple(chosen["path"][1:]),
                intent=IntentKind.HARVEST,
                stage=stage,
                summary=f"Freeform harvest ({steps} step{'s' if steps != 1 else ''})",
                reachable_empty=chosen["free_empty"],
                tail_steps=chosen["tail_steps"],
            )

        coil_move, coil_route, coil_empty, tail_steps = self._find_tail_coil_move(
            serpent, apple_positions
        )
        if coil_move is not None:
            return MovePlan(
                next_cell=coil_move,
                route=coil_route,
                intent=IntentKind.COIL,
                stage=stage,
                summary=f"Coil toward tail (L={tail_steps})",
                reachable_empty=coil_empty,
                tail_steps=tail_steps,
            )

        scav_move, scav_empty = self._find_scavenge_move(serpent, apple_positions)
        if scav_move is not None:
            return MovePlan(
                next_cell=scav_move,
                route=(scav_move,),
                intent=IntentKind.SCAVENGE,
                stage=stage,
                summary="Scavenge open pocket",
                reachable_empty=scav_empty,
                tail_steps=0,
            )

        return MovePlan(
            next_cell=None,
            route=(),
            intent=IntentKind.HALT,
            stage=stage,
            summary="No legal move left",
            reachable_empty=0,
            tail_steps=0,
        )
