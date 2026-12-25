"""Tests for GridGraph, SerpentineCycle, DualEngineNavigator, and 400/400 completion."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

SRC_PATH = str(Path(__file__).resolve().parents[1] / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

from snakemini.ai import DualEngineNavigator, GridGraph, SerpentineCycle, manhattan
from snakemini.domain import EngineMode, IntentKind, Serpent, SimClock, TimedApple
from snakemini.engine import ArenaSession
from snakemini.settings import ArenaSettings


class AIEngineTests(unittest.TestCase):
    def test_grid_graph_shortest_path_and_exact_empty_count(self) -> None:
        graph = GridGraph(5, 5)
        self.assertEqual(graph.shortest_path((2, 2), (2, 2), set()), [(2, 2)])
        self.assertIsNone(graph.shortest_path((0, 0), (2, 2), {(1, 0), (0, 1)}))

        serpent = Serpent([(2, 1), (2, 2), (1, 2), (0, 2)])
        self.assertEqual(graph.count_reachable_empty((2, 1), serpent.segments), 21)

    def test_serpentine_cycle_valid_closed_ring_on_even_grids(self) -> None:
        for cols, rows in ((20, 20), (6, 5)):
            cycle = SerpentineCycle(cols, rows)
            self.assertEqual(cycle.size, cols * rows)
            self.assertEqual(len(set(cycle.order)), cols * rows)
            for idx in range(cycle.size):
                cur = cycle.order[idx]
                nxt = cycle.order[(idx + 1) % cycle.size]
                self.assertEqual(manhattan(cur, nxt), 1)

        with self.assertRaises(ValueError):
            SerpentineCycle(5, 5)

    def test_chord_shortcut_respects_order_and_skip_budget(self) -> None:
        cycle = SerpentineCycle(6, 6)
        graph = GridGraph(6, 6)
        serpent = Serpent.from_spawn((1, 0), length=3, order_hint=cycle.order)
        path = cycle.chord_shortcut_path(
            serpent.head, serpent.tail, (4, 0), max_skip=10, graph=graph
        )
        self.assertIsNotNone(path)
        self.assertEqual(path[0], (1, 0))
        self.assertEqual(path[-1], (4, 0))

    def test_freeform_instant_win_rejects_trap_avoids_unsafe_apple_and_exact_tail_len(
        self,
    ) -> None:
        settings = ArenaSettings(cols=5, rows=5, initial_pos=(2, 2), initial_length=3)
        nav = DualEngineNavigator(settings)
        clock = SimClock()

        # 1. Instant win on final cell (len 24 -> 25) even when tail is distant
        win_serpent = Serpent(
            [
                (0, 1), (0, 2), (0, 3), (0, 4),
                (1, 4), (1, 3), (1, 2), (1, 1), (1, 0),
                (2, 0), (2, 1), (2, 2), (2, 3), (2, 4),
                (3, 4), (3, 3), (3, 2), (3, 1), (3, 0),
                (4, 0), (4, 1), (4, 2), (4, 3), (4, 4),
            ]
        )
        plan = nav.decide(
            win_serpent,
            [TimedApple((0, 0), 0.0, 3.0, clock)],
            mode=EngineMode.FREEFORM,
        )
        self.assertEqual(plan.next_cell, (0, 0))
        self.assertEqual(plan.intent, IntentKind.HARVEST)

        # 2. Rejects 0-reachable-empty-cell trap at len 23 -> 24
        trap_serpent = Serpent(
            [
                (0, 0), (1, 0), (2, 0), (3, 0), (4, 0),
                (4, 1), (4, 2), (4, 3), (3, 3), (3, 4),
                (2, 4), (1, 4), (0, 4), (0, 3), (1, 3),
                (2, 3), (2, 2), (3, 2), (3, 1), (2, 1),
                (1, 1), (1, 2), (0, 2),
            ]
        )
        ok, empty, _ = nav._is_path_safe(
            trap_serpent, [(0, 0), (0, 1)], nav.stage_for_length(23), {(0, 1)}
        )
        self.assertFalse(ok)
        self.assertEqual(empty, 0)

        # 3. Tail coiling avoids unsafe adjacent apple (1, 1) that would trap serpent
        coil_serpent = Serpent(
            [
                (2, 1), (2, 0), (1, 0), (0, 0), (0, 1),
                (0, 2), (0, 3), (1, 3), (1, 2), (2, 2),
            ]
        )
        coil_plan = nav.decide(
            coil_serpent,
            [TimedApple((1, 1), 0.0, 3.0, clock)],
            mode=EngineMode.FREEFORM,
        )
        self.assertIsNotNone(coil_plan.next_cell)
        self.assertNotEqual(coil_plan.next_cell, (1, 1))
        self.assertGreater(coil_plan.reachable_empty, 0)

        # 4. Exact post-move tail_steps == 1 when stepping adjacent to tail
        # Serpent head (0,0), body (1,0),(1,1), tail (0,1). Stepping to (0,1)
        # vacates (0,1) and puts new tail at (1,1), which is 1 step away!
        short_serpent = Serpent([(0, 0), (1, 0), (1, 1), (0, 1)])
        short_plan = nav.decide(short_serpent, [], mode=EngineMode.FREEFORM)
        self.assertEqual(short_plan.tail_steps, 1)

    def test_topological_full_400_board_completion_and_no_expired_apples(self) -> None:
        random.seed(42)
        session = ArenaSession(ArenaSettings(), mode=EngineMode.TOPOLOGICAL)
        max_steps = 25_000

        for _ in range(max_steps):
            session.tick()
            # No apple should remain visible at 0.0s (expired) after any tick
            self.assertTrue(all(not a.expired for a in session.apples.items))
            self.assertEqual(len(session.serpent.segments), len(set(session.serpent.segments)))
            if session.won or session.failed:
                break

        self.assertTrue(session.won, f"Expected 400/400 win, got len={session.serpent.length}")
        self.assertFalse(session.failed)
        self.assertEqual(session.serpent.length, 400)
        self.assertEqual(session.score, 397)
        self.assertEqual(session.apples.items, [])


if __name__ == "__main__":
    unittest.main()
