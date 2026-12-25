"""Headless Pygame tests for Studio UI rendering and interactive controls."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

SRC_PATH = str(Path(__file__).resolve().parents[1] / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

try:
    import pygame
except ImportError:  # pragma: no cover - optional headless skip when pygame absent
    pygame = None  # type: ignore[assignment]

from snakemini.domain import EngineMode


@unittest.skipIf(pygame is None, "pygame is not installed in this Python environment")
class StudioUIHeadlessTests(unittest.TestCase):
    def setUp(self) -> None:
        from snakemini.ui import ArenaApp

        self.app = ArenaApp()

    def tearDown(self) -> None:
        pygame.quit()

    def test_render_states_and_click_all_buttons(self) -> None:
        # Render initial active frame
        self.app.step_and_render()
        self.assertEqual(self.app.session.steps, 1)

        # Header button: Pause & Resume via exact collider center
        self.app._handle_click(self.app.renderer.action_rects["pause"].center)
        self.assertTrue(self.app.session.paused)
        frozen_time = self.app.session.clock.now
        self.app.step_and_render()
        self.assertEqual(self.app.session.clock.now, frozen_time)
        self.app._handle_click(self.app.renderer.action_rects["pause"].center)
        self.assertFalse(self.app.session.paused)

        # Header button: Mode toggle (Topo <-> Free)
        self.assertEqual(self.app.session.mode, EngineMode.TOPOLOGICAL)
        self.app._handle_click(self.app.renderer.action_rects["mode"].center)
        self.assertEqual(self.app.session.mode, EngineMode.FREEFORM)
        self.app._handle_click(self.app.renderer.action_rects["mode"].center)
        self.assertEqual(self.app.session.mode, EngineMode.TOPOLOGICAL)

        # Header buttons: Route & Cycle overlays
        self.app._handle_click(self.app.renderer.action_rects["route"].center)
        self.assertFalse(self.app.show_route)
        self.app._handle_click(self.app.renderer.action_rects["guide"].center)
        self.assertTrue(self.app.show_cycle)
        self.app.step_and_render()

        # All 5 speed preset buttons
        for idx, rect in enumerate(self.app.renderer.speed_rects):
            self.app._handle_click(rect.center)
            self.assertEqual(self.app.speed_idx, idx)

        # Reset button
        self.app._handle_click(self.app.renderer.action_rects["reset"].center)
        self.assertEqual(self.app.session.steps, 0)
        self.assertEqual(self.app.session.score, 0)

        # Victory overlay rendering
        self.app.session.won = True
        self.app.step_and_render()


if __name__ == "__main__":
    unittest.main()
