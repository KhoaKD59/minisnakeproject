"""Tests for clock, timed apple spawner, serpent state, and Pygame decoupling."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

SRC_PATH = str(Path(__file__).resolve().parents[1] / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

from snakemini.ai.hamiltonian import SerpentineCycle
from snakemini.domain import AppleField, Serpent, SimClock, TimedApple


class DomainTests(unittest.TestCase):
    def test_sim_clock_advance_and_reset(self) -> None:
        clock = SimClock()
        self.assertEqual(clock(), 0.0)
        clock.advance(0.25)
        self.assertAlmostEqual(clock(), 0.25)
        clock.reset()
        self.assertEqual(clock(), 0.0)

    def test_timed_apple_expiration_at_zero_and_freshness(self) -> None:
        clock = SimClock(now=10.0)
        apple = TimedApple(cell=(3, 4), spawned_at=10.0, ttl=3.0, clock=clock)
        self.assertAlmostEqual(apple.freshness, 1.0)
        self.assertFalse(apple.expired)

        clock.advance(1.5)
        self.assertAlmostEqual(apple.time_left, 1.5)
        self.assertAlmostEqual(apple.freshness, 0.5)
        self.assertFalse(apple.expired)

        # At exact TTL (0.0s left), apple must immediately count as expired
        clock.advance(1.5)
        self.assertEqual(apple.time_left, 0.0)
        self.assertTrue(apple.expired)

    def test_apple_field_prunes_expired_and_handles_full_board(self) -> None:
        clock = SimClock()
        serpent = Serpent.from_spawn((2, 2), length=3)
        field = AppleField(
            cols=4, rows=4, min_apples=2, max_apples=2, ttl=3.0, clock=clock
        )
        field.reset(serpent.occupied_all)
        self.assertEqual(len(field.items), 2)
        self.assertTrue(field.positions().isdisjoint(serpent.occupied_all))

        clock.advance(3.0)
        field.replenish(serpent.occupied_all)
        self.assertEqual(len(field.items), 2)
        self.assertTrue(all(not item.expired for item in field.items))

        target = next(iter(field.positions()))
        self.assertTrue(field.consume(target))
        self.assertFalse(field.consume((99, 99)))

        full = {(x, y) for x in range(4) for y in range(4)}
        field.items.clear()
        field.replenish(full)
        self.assertEqual(field.items, [])

    def test_serpent_cycle_spawn_and_heading_updates(self) -> None:
        cycle = SerpentineCycle(6, 6)
        serpent = Serpent.from_spawn((3, 3), length=3, order_hint=cycle.order)
        self.assertEqual(serpent.length, 3)
        self.assertTrue(cycle.is_serpent_ordered(serpent.segments))

        nxt = cycle.next_in_cycle(serpent.head)
        expected_heading = (nxt[0] - serpent.head[0], nxt[1] - serpent.head[1])
        serpent.step(nxt, grow=False)
        self.assertEqual(serpent.length, 3)
        self.assertEqual(serpent.heading, expected_heading)

        nxt2 = cycle.next_in_cycle(serpent.head)
        serpent.step(nxt2, grow=True)
        self.assertEqual(serpent.length, 4)

    def test_headless_engine_imports_without_pygame(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = SRC_PATH
        code = (
            "import sys; sys.modules['pygame'] = None; "
            "from snakemini import ArenaSession, EngineMode; "
            "s = ArenaSession(); s.tick(); assert s.steps == 1"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)


if __name__ == "__main__":
    unittest.main()
