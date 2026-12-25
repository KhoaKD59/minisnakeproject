"""Pygame application loop and input controller for Snakemini Studio."""

from __future__ import annotations

import pygame

from ..engine import ArenaSession
from ..settings import ArenaSettings
from .renderer import ArenaRenderer
from .theme import WINDOW_H, WINDOW_W


class ArenaApp:
    """Interactive Pygame application wrapper around ``ArenaSession``."""

    def __init__(self, settings: ArenaSettings | None = None) -> None:
        pygame.init()
        self.settings: ArenaSettings = settings or ArenaSettings()
        pygame.display.set_caption("Snakemini Studio - Topological A* Navigator")
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        self.clock = pygame.time.Clock()

        self.session: ArenaSession = ArenaSession(self.settings)
        self.renderer: ArenaRenderer = ArenaRenderer(
            self.screen, self.settings, cycle=self.session.navigator.cycle
        )

        self.speed_idx: int = self.settings.default_speed_idx
        self.show_route: bool = True
        self.show_cycle: bool = False
        self.running: bool = True

    @property
    def current_fps(self) -> int:
        """Return display FPS for the active playback preset."""
        return self.settings.speed_presets[self.speed_idx].fps

    def handle_events(self) -> None:
        """Handle window, keyboard, and mouse interactions."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN:
                self._handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_click(event.pos)

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self.running = False
        elif key == pygame.K_SPACE:
            self.session.toggle_pause()
        elif key == pygame.K_r:
            self.session.reset()
        elif key == pygame.K_m:
            self.session.toggle_mode()
        elif key == pygame.K_p:
            self.show_route = not self.show_route
        elif key == pygame.K_g:
            self.show_cycle = not self.show_cycle
        elif key in (pygame.K_1, pygame.K_KP1):
            self.speed_idx = 0
        elif key in (pygame.K_2, pygame.K_KP2):
            self.speed_idx = 1
        elif key in (pygame.K_3, pygame.K_KP3):
            self.speed_idx = 2
        elif key in (pygame.K_4, pygame.K_KP4):
            self.speed_idx = 3
        elif key in (pygame.K_5, pygame.K_KP5):
            self.speed_idx = 4
        elif key == pygame.K_RIGHT:
            self.speed_idx = (self.speed_idx + 1) % len(self.settings.speed_presets)
        elif key == pygame.K_LEFT:
            self.speed_idx = (self.speed_idx - 1) % len(self.settings.speed_presets)

    def _handle_click(self, pos: tuple[int, int]) -> None:
        rects = self.renderer.action_rects
        if rects["pause"].collidepoint(pos):
            self.session.toggle_pause()
        elif rects["reset"].collidepoint(pos):
            self.session.reset()
        elif rects["mode"].collidepoint(pos):
            self.session.toggle_mode()
        elif rects["route"].collidepoint(pos):
            self.show_route = not self.show_route
        elif rects["guide"].collidepoint(pos):
            self.show_cycle = not self.show_cycle
        else:
            for idx, rect in enumerate(self.renderer.speed_rects):
                if rect.collidepoint(pos):
                    self.speed_idx = idx
                    break

    def step_and_render(self) -> None:
        """Advance simulation by one tick and render the resulting frame."""
        self.session.tick()
        self.renderer.render(
            telemetry=self.session.snapshot(),
            serpent=self.session.serpent,
            apples=self.session.apples.items,
            speed_idx=self.speed_idx,
            show_route=self.show_route,
            show_cycle=self.show_cycle,
        )

    def run(self) -> None:
        """Run the main Pygame application loop."""
        while self.running:
            self.handle_events()
            if not self.running:
                break
            self.step_and_render()
            self.clock.tick(self.current_fps)
        pygame.quit()
