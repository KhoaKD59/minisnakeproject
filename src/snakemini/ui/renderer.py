"""Studio UI renderer featuring a connected-ribbon serpent and live telemetry dock."""

from __future__ import annotations

import math

import pygame

from ..ai.hamiltonian import SerpentineCycle
from ..domain.apple_spawner import TimedApple
from ..domain.serpent import Serpent
from ..domain.types import Coord, EngineMode, IntentKind, TacticalStage
from ..engine import Telemetry
from ..settings import ArenaSettings
from .theme import (
    ACCENT_AMBER,
    ACCENT_CORAL,
    ACCENT_CYAN,
    ACCENT_EMERALD,
    ACCENT_INDIGO,
    APPLE_CRIT,
    APPLE_FRESH,
    APPLE_WARN,
    BG_CANVAS,
    BG_CARD,
    BG_CARD_ELEVATED,
    BG_HEADER,
    BG_TRACK,
    BOARD_X,
    BOARD_Y,
    BODY_END,
    BODY_START,
    BORDER_ACCENT,
    BORDER_SUBTLE,
    BTN_ACTIVE_BLUE,
    BTN_ACTIVE_EMERALD,
    BTN_ACTIVE_INDIGO,
    BTN_DANGER,
    BTN_NEUTRAL,
    CYCLE_GUIDE_RGBA,
    DOCK_INNER_W,
    DOCK_PAD,
    DOCK_W,
    DOCK_X,
    HEAD_EYE_DARK,
    HEAD_FILL,
    HEADER_H,
    ROUTE_COIL_RGBA,
    ROUTE_HARVEST_RGBA,
    SPINE_RGBA,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TILE_DARK,
    TILE_LIGHT,
    WHITE,
    WINDOW_H,
    WINDOW_W,
)


def _lerp_color(
    start: tuple[int, int, int], end: tuple[int, int, int], t: float
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(start[0] + (end[0] - start[0]) * t),
        int(start[1] + (end[1] - start[1]) * t),
        int(start[2] + (end[2] - start[2]) * t),
    )


def _load_font(size: int, bold: bool = False, mono: bool = False) -> pygame.font.Font:
    candidates = (
        ["Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Courier New"]
        if mono
        else ["Segoe UI", "Inter", "Arial", "DejaVu Sans"]
    )
    for name in candidates:
        try:
            matched = pygame.font.match_font(name, bold=bold)
        except (TypeError, pygame.error):
            matched = None
        if matched:
            try:
                return pygame.font.Font(matched, size)
            except (OSError, TypeError, pygame.error):
                continue
    return pygame.font.Font(None, size)


class ArenaRenderer:
    """Render the Snakemini Studio layout onto a Pygame surface."""

    def __init__(
        self,
        screen: pygame.Surface,
        settings: ArenaSettings,
        cycle: SerpentineCycle | None = None,
    ) -> None:
        self.screen = screen
        self.settings = settings
        self.board_w, self.board_h = settings.board_px

        self.font_brand = _load_font(18, bold=True)
        self.font_big = _load_font(26, bold=True)
        self.font_h2 = _load_font(14, bold=True)
        self.font_body = _load_font(12, bold=False)
        self.font_bold = _load_font(12, bold=True)
        self.font_small = _load_font(11, bold=True)
        self.font_mono = _load_font(11, bold=True, mono=True)
        self.font_overlay = _load_font(28, bold=True)

        self._board_bg = self._build_checkerboard()
        self._cycle_surface = self._build_cycle_overlay(cycle)
        self._board_layer = pygame.Surface((self.board_w, self.board_h), pygame.SRCALPHA)
        self._route_layer = pygame.Surface((self.board_w, self.board_h), pygame.SRCALPHA)
        self._spine_layer = pygame.Surface((self.board_w, self.board_h), pygame.SRCALPHA)
        self._glow_layer = pygame.Surface(
            (settings.tile_px, settings.tile_px), pygame.SRCALPHA
        )
        self._overlay_layer = pygame.Surface(
            (self.board_w, self.board_h), pygame.SRCALPHA
        )

        self.action_rects: dict[str, pygame.Rect] = {
            "pause": pygame.Rect(382, 11, 122, 34),
            "reset": pygame.Rect(512, 11, 96, 34),
            "mode": pygame.Rect(616, 11, 148, 34),
            "route": pygame.Rect(772, 11, 124, 34),
            "guide": pygame.Rect(904, 11, 118, 34),
        }

        btn_count = len(settings.speed_presets)
        gap = 6
        btn_w = (DOCK_INNER_W - gap * (btn_count - 1)) // btn_count
        start_x = DOCK_X + DOCK_PAD
        self.speed_rects: list[pygame.Rect] = [
            pygame.Rect(start_x + idx * (btn_w + gap), 654, btn_w, 40)
            for idx in range(btn_count)
        ]

    def _build_checkerboard(self) -> pygame.Surface:
        surface = pygame.Surface((self.board_w, self.board_h))
        tile = self.settings.tile_px
        for col in range(self.settings.cols):
            for row in range(self.settings.rows):
                color = TILE_DARK if (col + row) % 2 == 0 else TILE_LIGHT
                pygame.draw.rect(
                    surface, color, pygame.Rect(col * tile, row * tile, tile, tile)
                )
        return surface

    def _build_cycle_overlay(
        self, cycle: SerpentineCycle | None
    ) -> pygame.Surface | None:
        if cycle is None:
            return None
        surface = pygame.Surface((self.board_w, self.board_h), pygame.SRCALPHA)
        tile = self.settings.tile_px
        pts = [
            (cell[0] * tile + tile // 2, cell[1] * tile + tile // 2)
            for cell in cycle.order
        ]
        if len(pts) >= 2:
            pygame.draw.lines(surface, CYCLE_GUIDE_RGBA, True, pts, 2)
        return surface

    def render(
        self,
        telemetry: Telemetry,
        serpent: Serpent,
        apples: list[TimedApple],
        speed_idx: int,
        show_route: bool,
        show_cycle: bool,
    ) -> None:
        """Render full Studio frame: header bar, left telemetry dock, and arena."""
        self.screen.fill(BG_CANVAS)
        self._draw_header(telemetry, show_route, show_cycle)
        self._draw_dock(telemetry, apples, speed_idx)
        self._draw_arena(telemetry, serpent, apples, show_route, show_cycle)
        pygame.display.flip()

    def _draw_header(
        self, telemetry: Telemetry, show_route: bool, show_cycle: bool
    ) -> None:
        pygame.draw.rect(self.screen, BG_HEADER, pygame.Rect(0, 0, WINDOW_W, HEADER_H))
        pygame.draw.line(
            self.screen, BORDER_SUBTLE, (0, HEADER_H - 1), (WINDOW_W, HEADER_H - 1), 1
        )

        brand = self.font_brand.render("SNAKEMINI", True, ACCENT_AMBER)
        subtitle = self.font_small.render("STUDIO", True, TEXT_SECONDARY)
        self.screen.blit(brand, (DOCK_X, 11))
        self.screen.blit(subtitle, (DOCK_X, 34))

        if telemetry.won:
            status_text, status_color = "PERFECT 400/400", ACCENT_EMERALD
        elif telemetry.failed:
            status_text, status_color = "HALTED", ACCENT_CORAL
        elif telemetry.paused:
            status_text, status_color = "PAUSED", ACCENT_CYAN
        else:
            status_text, status_color = "LIVE", ACCENT_EMERALD

        pill_rect = pygame.Rect(142, 14, 128, 28)
        pygame.draw.rect(self.screen, BG_CARD_ELEVATED, pill_rect, border_radius=14)
        pygame.draw.rect(self.screen, status_color, pill_rect, width=1, border_radius=14)
        dot_center = (pill_rect.x + 14, pill_rect.centery)
        pygame.draw.circle(self.screen, status_color, dot_center, 4)
        status_surf = self.font_small.render(status_text, True, status_color)
        self.screen.blit(
            status_surf,
            status_surf.get_rect(midleft=(pill_rect.x + 24, pill_rect.centery)),
        )

        self._draw_pill_button(
            self.action_rects["pause"],
            "Resume [Space]" if telemetry.paused else "Pause [Space]",
            BTN_ACTIVE_BLUE if telemetry.paused else BTN_NEUTRAL,
        )
        self._draw_pill_button(
            self.action_rects["reset"], "Reset [R]", BTN_DANGER
        )
        mode_tag = "Topo" if telemetry.mode == EngineMode.TOPOLOGICAL else "Free"
        self._draw_pill_button(
            self.action_rects["mode"],
            f"Engine: {mode_tag} [M]",
            BTN_ACTIVE_INDIGO
            if telemetry.mode == EngineMode.TOPOLOGICAL
            else BTN_NEUTRAL,
        )
        self._draw_pill_button(
            self.action_rects["route"],
            f"Route: {'ON' if show_route else 'OFF'} [P]",
            BTN_ACTIVE_EMERALD if show_route else BTN_NEUTRAL,
        )
        self._draw_pill_button(
            self.action_rects["guide"],
            f"Cycle: {'ON' if show_cycle else 'OFF'} [G]",
            BTN_ACTIVE_INDIGO if show_cycle else BTN_NEUTRAL,
        )

    def _draw_pill_button(
        self, rect: pygame.Rect, label: str, bg: tuple[int, int, int]
    ) -> None:
        pygame.draw.rect(self.screen, bg, rect, border_radius=8)
        pygame.draw.rect(self.screen, BORDER_ACCENT, rect, width=1, border_radius=8)
        text = self.font_small.render(label, True, WHITE)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def _draw_dock(
        self, telemetry: Telemetry, apples: list[TimedApple], speed_idx: int
    ) -> None:
        self._draw_completion_card(telemetry)
        self._draw_navigator_card(telemetry)
        self._draw_apple_radar_card(apples)
        self._draw_speed_card(speed_idx)

    def _draw_card_box(self, y: int, h: int) -> pygame.Rect:
        rect = pygame.Rect(DOCK_X, y, DOCK_W, h)
        pygame.draw.rect(self.screen, BG_CARD, rect, border_radius=12)
        pygame.draw.rect(self.screen, BORDER_SUBTLE, rect, width=1, border_radius=12)
        return rect

    def _draw_completion_card(self, telemetry: Telemetry) -> None:
        self._draw_card_box(70, 152)
        left = DOCK_X + DOCK_PAD
        right = DOCK_X + DOCK_W - DOCK_PAD

        hdr = self.font_small.render("BOARD COMPLETION", True, TEXT_MUTED)
        self.screen.blit(hdr, (left, 82))

        pct = (telemetry.length / telemetry.capacity) * 100.0
        pct_surf = self.font_big.render(f"{pct:.1f}%", True, ACCENT_EMERALD)
        self.screen.blit(pct_surf, (left, 100))

        tiles_surf = self.font_h2.render(
            f"{telemetry.length} / {telemetry.capacity} tiles", True, TEXT_PRIMARY
        )
        self.screen.blit(tiles_surf, tiles_surf.get_rect(right=right, centery=115))

        track_rect = pygame.Rect(left, 138, DOCK_INNER_W, 10)
        pygame.draw.rect(self.screen, BG_TRACK, track_rect, border_radius=5)
        fill_w = max(4, int(DOCK_INNER_W * min(1.0, telemetry.length / telemetry.capacity)))
        fill_color = _lerp_color(
            ACCENT_AMBER, ACCENT_EMERALD, telemetry.length / telemetry.capacity
        )
        pygame.draw.rect(
            self.screen,
            fill_color,
            pygame.Rect(left, 138, fill_w, 10),
            border_radius=5,
        )

        metrics = [
            ("Harvested", f"{telemetry.score}", left, 162, ACCENT_EMERALD),
            ("Best Run", f"{telemetry.high_score}", left + 162, 162, ACCENT_AMBER),
            ("Sim Time", f"{telemetry.sim_time:.1f}s", left, 190, TEXT_PRIMARY),
            ("Steps", f"{telemetry.steps:,}", left + 162, 190, TEXT_SECONDARY),
        ]
        for label, val, mx, my, color in metrics:
            lbl_s = self.font_body.render(f"{label}:", True, TEXT_MUTED)
            val_s = self.font_bold.render(val, True, color)
            self.screen.blit(lbl_s, (mx, my))
            self.screen.blit(val_s, (mx + lbl_s.get_width() + 6, my))

    def _draw_navigator_card(self, telemetry: Telemetry) -> None:
        self._draw_card_box(234, 166)
        left = DOCK_X + DOCK_PAD
        right = DOCK_X + DOCK_W - DOCK_PAD

        hdr = self.font_small.render("NAVIGATOR INTELLIGENCE", True, TEXT_MUTED)
        self.screen.blit(hdr, (left, 246))

        plan = telemetry.plan
        mode_color = (
            ACCENT_EMERALD if telemetry.mode == EngineMode.TOPOLOGICAL else ACCENT_CYAN
        )
        mode_badge = pygame.Rect(left, 266, 144, 24)
        pygame.draw.rect(self.screen, BG_CARD_ELEVATED, mode_badge, border_radius=6)
        pygame.draw.rect(self.screen, mode_color, mode_badge, width=1, border_radius=6)
        m_txt = self.font_small.render(telemetry.mode.value, True, mode_color)
        self.screen.blit(m_txt, m_txt.get_rect(center=mode_badge.center))

        stage_colors = {
            TacticalStage.SPRINT: ACCENT_EMERALD,
            TacticalStage.CRUISE: ACCENT_AMBER,
            TacticalStage.SWEEP: ACCENT_CORAL,
        }
        st_color = stage_colors[plan.stage]
        stage_badge = pygame.Rect(right - 134, 266, 134, 24)
        pygame.draw.rect(self.screen, BG_CARD_ELEVATED, stage_badge, border_radius=6)
        pygame.draw.rect(self.screen, st_color, stage_badge, width=1, border_radius=6)
        s_txt = self.font_small.render(plan.stage.value, True, st_color)
        self.screen.blit(s_txt, s_txt.get_rect(center=stage_badge.center))

        intent_color = {
            IntentKind.HARVEST: ACCENT_AMBER,
            IntentKind.COIL: ACCENT_INDIGO,
            IntentKind.SCAVENGE: ACCENT_CYAN,
            IntentKind.HALT: ACCENT_CORAL,
        }[plan.intent]
        summary_s = self.font_h2.render(plan.summary, True, intent_color)
        self.screen.blit(summary_s, (left, 300))

        unoccupied = telemetry.capacity - telemetry.length
        rows = [
            ("Reachable Empty", f"{plan.reachable_empty} tiles", ACCENT_EMERALD),
            (
                "Head -> Tail Steps",
                f"{plan.tail_steps} step{'s' if plan.tail_steps != 1 else ''}",
                ACCENT_INDIGO,
            ),
            ("Unoccupied Board", f"{unoccupied} tiles", TEXT_PRIMARY),
        ]
        y = 328
        for label, val, color in rows:
            lbl_s = self.font_body.render(label, True, TEXT_SECONDARY)
            val_s = self.font_bold.render(val, True, color)
            self.screen.blit(lbl_s, (left, y))
            self.screen.blit(val_s, val_s.get_rect(right=right, top=y))
            y += 23

    def _draw_apple_radar_card(self, apples: list[TimedApple]) -> None:
        self._draw_card_box(412, 164)
        left = DOCK_X + DOCK_PAD
        right = DOCK_X + DOCK_W - DOCK_PAD

        hdr = self.font_small.render("LIVE APPLE RADAR", True, TEXT_MUTED)
        ttl_s = self.font_small.render(
            f"TTL {self.settings.apple_ttl:.1f}s", True, TEXT_SECONDARY
        )
        self.screen.blit(hdr, (left, 424))
        self.screen.blit(ttl_s, ttl_s.get_rect(right=right, top=424))

        for slot in range(3):
            row_y = 454 + slot * 38
            if slot < len(apples):
                apple = apples[slot]
                coord_txt = f"#{slot + 1} ({apple.cell[0]:02d},{apple.cell[1]:02d})"
                coord_s = self.font_mono.render(coord_txt, True, TEXT_PRIMARY)
                self.screen.blit(coord_s, (left, row_y + 2))

                bar_x = left + 96
                bar_w = 166
                pygame.draw.rect(
                    self.screen,
                    BG_TRACK,
                    pygame.Rect(bar_x, row_y + 4, bar_w, 10),
                    border_radius=5,
                )
                ratio = max(0.0, min(1.0, apple.freshness))
                color = self._apple_color(ratio)
                fill_w = max(2, int(bar_w * ratio)) if ratio > 0 else 0
                if fill_w > 0:
                    pygame.draw.rect(
                        self.screen,
                        color,
                        pygame.Rect(bar_x, row_y + 4, fill_w, 10),
                        border_radius=5,
                    )

                time_s = self.font_mono.render(
                    f"{apple.time_left:.1f}s", True, color
                )
                self.screen.blit(time_s, time_s.get_rect(right=right, top=row_y + 2))
            else:
                idle_s = self.font_body.render(
                    f"#{slot + 1}  --  slot standby", True, TEXT_MUTED
                )
                self.screen.blit(idle_s, (left, row_y + 2))

    def _draw_speed_card(self, speed_idx: int) -> None:
        self._draw_card_box(588, 120)
        left = DOCK_X + DOCK_PAD
        right = DOCK_X + DOCK_W - DOCK_PAD

        hdr = self.font_small.render("PLAYBACK SPEED [1-5 / ARROWS]", True, TEXT_MUTED)
        self.screen.blit(hdr, (left, 600))

        preset = self.settings.speed_presets[speed_idx]
        cur_s = self.font_h2.render(
            f"{preset.label} {preset.tag}  ·  {preset.fps} FPS",
            True,
            ACCENT_AMBER,
        )
        self.screen.blit(cur_s, (left, 622))

        for idx, (rect, item) in enumerate(
            zip(self.speed_rects, self.settings.speed_presets)
        ):
            active = idx == speed_idx
            bg = BTN_ACTIVE_INDIGO if active else BG_CARD_ELEVATED
            border = ACCENT_AMBER if active else BORDER_SUBTLE
            pygame.draw.rect(self.screen, bg, rect, border_radius=8)
            pygame.draw.rect(self.screen, border, rect, width=1, border_radius=8)

            top_s = self.font_small.render(item.label, True, WHITE if active else TEXT_PRIMARY)
            sub_s = self.font_small.render(
                f"{item.fps}", True, ACCENT_AMBER if active else TEXT_MUTED
            )
            self.screen.blit(top_s, top_s.get_rect(centerx=rect.centerx, top=rect.y + 6))
            self.screen.blit(sub_s, sub_s.get_rect(centerx=rect.centerx, top=rect.y + 21))

    @staticmethod
    def _apple_color(freshness: float) -> tuple[int, int, int]:
        if freshness > 2.0 / 3.0:
            return APPLE_FRESH
        if freshness > 1.0 / 3.0:
            return APPLE_WARN
        return APPLE_CRIT

    def _draw_arena(
        self,
        telemetry: Telemetry,
        serpent: Serpent,
        apples: list[TimedApple],
        show_route: bool,
        show_cycle: bool,
    ) -> None:
        bezel = pygame.Rect(BOARD_X - 4, BOARD_Y - 4, self.board_w + 8, self.board_h + 8)
        pygame.draw.rect(self.screen, BG_CARD, bezel, border_radius=10)
        pygame.draw.rect(self.screen, BORDER_ACCENT, bezel, width=2, border_radius=10)

        self._board_layer.blit(self._board_bg, (0, 0))
        if show_cycle and self._cycle_surface is not None:
            self._board_layer.blit(self._cycle_surface, (0, 0))
        if show_route and telemetry.plan.route:
            self._draw_route(serpent.head, telemetry.plan.route, telemetry.plan.intent)
        self._draw_apples(apples)
        self._draw_serpent(serpent)

        if telemetry.won:
            self._draw_board_overlay(
                "PERFECT 400 / 400 CLEAR!",
                f"Harvested all {telemetry.score} apples in {telemetry.sim_time:.1f}s ({telemetry.steps:,} steps) · Press R",
                ACCENT_EMERALD,
            )
        elif telemetry.failed:
            self._draw_board_overlay(
                "SESSION HALTED",
                "No valid move remained · Press R to restart",
                ACCENT_CORAL,
            )
        elif telemetry.paused:
            self._draw_board_overlay(
                "PAUSED",
                "Simulation clock frozen · Press SPACE to resume",
                ACCENT_CYAN,
            )

        self.screen.blit(self._board_layer, (BOARD_X, BOARD_Y))

    def _draw_route(
        self, head: Coord, route: tuple[Coord, ...], intent: IntentKind
    ) -> None:
        tile = self.settings.tile_px
        pts = [(head[0] * tile + tile // 2, head[1] * tile + tile // 2)]
        pts.extend(
            (cell[0] * tile + tile // 2, cell[1] * tile + tile // 2)
            for cell in route
        )
        if len(pts) < 2:
            return

        self._route_layer.fill((0, 0, 0, 0))
        color = ROUTE_HARVEST_RGBA if intent == IntentKind.HARVEST else ROUTE_COIL_RGBA
        pygame.draw.lines(self._route_layer, color, False, pts, 3)
        for pt in pts[1:-1]:
            pygame.draw.circle(self._route_layer, color, pt, 3)
        if intent == IntentKind.HARVEST:
            pygame.draw.circle(self._route_layer, color, pts[-1], 8, width=2)
        self._board_layer.blit(self._route_layer, (0, 0))

    def _draw_apples(self, apples: list[TimedApple]) -> None:
        tile = self.settings.tile_px
        radius = tile // 2 - 5
        for apple in apples:
            x = apple.cell[0] * tile
            y = apple.cell[1] * tile
            center = (x + tile // 2, y + tile // 2)
            ratio = max(0.0, min(1.0, apple.freshness))
            color = self._apple_color(ratio)

            self._glow_layer.fill((0, 0, 0, 0))
            pygame.draw.circle(
                self._glow_layer,
                (*color, 55),
                (tile // 2, tile // 2),
                radius + 4,
            )
            self._board_layer.blit(self._glow_layer, (x, y))
            pygame.draw.circle(self._board_layer, color, center, radius)

            if ratio > 0.04:
                ring = pygame.Rect(
                    center[0] - radius - 2,
                    center[1] - radius - 2,
                    (radius + 2) * 2,
                    (radius + 2) * 2,
                )
                stop_angle = math.pi / 2
                start_angle = stop_angle - 2 * math.pi * ratio
                pygame.draw.arc(
                    self._board_layer, WHITE, ring, start_angle, stop_angle, 2
                )

            lbl = self.font_small.render(f"{apple.time_left:.1f}", True, HEAD_EYE_DARK)
            self._board_layer.blit(lbl, lbl.get_rect(center=center))

    def _draw_serpent(self, serpent: Serpent) -> None:
        """Draw a continuous connected-ribbon serpent leaving 8px channels between coils."""
        segments = list(serpent.segments)
        count = len(segments)
        if count == 0:
            return

        tile = self.settings.tile_px
        margin = 4
        band = tile - 2 * margin  # 24px ribbon inside 32px tile -> 8px gap between coils

        if count == 1:
            sx, sy = segments[0]
            pygame.draw.rect(
                self._board_layer,
                BODY_START,
                pygame.Rect(sx * tile + margin, sy * tile + margin, band, band),
                border_radius=8,
            )
        else:
            # Draw tail-to-head bridging ONLY consecutive segments (segments[i] <-> segments[i-1])
            for idx in range(count - 1, 0, -1):
                cur = segments[idx]
                nxt = segments[idx - 1]
                t = idx / max(1, count - 1)
                color = _lerp_color(BODY_START, BODY_END, t)

                min_x = min(cur[0], nxt[0]) * tile + margin
                min_y = min(cur[1], nxt[1]) * tile + margin
                span_w = abs(cur[0] - nxt[0]) * tile + band
                span_h = abs(cur[1] - nxt[1]) * tile + band
                pygame.draw.rect(
                    self._board_layer,
                    color,
                    pygame.Rect(min_x, min_y, span_w, span_h),
                    border_radius=8,
                )

            # Subtle directional spine connecting segment centers from tail to neck
            self._spine_layer.fill((0, 0, 0, 0))
            spine_pts = [
                (cell[0] * tile + tile // 2, cell[1] * tile + tile // 2)
                for cell in reversed(segments)
            ]
            if len(spine_pts) >= 2:
                pygame.draw.lines(self._spine_layer, SPINE_RGBA, False, spine_pts, 2)
                self._board_layer.blit(self._spine_layer, (0, 0))

        # Distinct Amber-Gold rounded head with directional eyes
        hx, hy = segments[0]
        head_rect = pygame.Rect(
            hx * tile + 3, hy * tile + 3, tile - 6, tile - 6
        )
        pygame.draw.rect(self._board_layer, HEAD_FILL, head_rect, border_radius=9)

        dx, dy = serpent.heading
        if dx == 0 and dy == 0:
            dy = -1
        cx = hx * tile + tile // 2
        cy = hy * tile + tile // 2
        eyes = (
            (cx + dx * 5 - dy * 5, cy + dy * 5 + dx * 5),
            (cx + dx * 5 + dy * 5, cy + dy * 5 - dx * 5),
        )
        for ex, ey in eyes:
            pygame.draw.circle(self._board_layer, HEAD_EYE_DARK, (ex, ey), 3)
            pygame.draw.circle(self._board_layer, WHITE, (ex + dx, ey + dy), 1)

    def _draw_board_overlay(
        self, title: str, subtitle: str, accent: tuple[int, int, int]
    ) -> None:
        self._overlay_layer.fill((*BG_CANVAS, 185))
        self._board_layer.blit(self._overlay_layer, (0, 0))

        card = pygame.Rect(self.board_w // 2 - 230, self.board_h // 2 - 58, 460, 116)
        pygame.draw.rect(self._board_layer, BG_CARD, card, border_radius=14)
        pygame.draw.rect(self._board_layer, accent, card, width=2, border_radius=14)

        title_s = self.font_overlay.render(title, True, accent)
        sub_s = self.font_body.render(subtitle, True, TEXT_PRIMARY)
        self._board_layer.blit(
            title_s, title_s.get_rect(center=(card.centerx, card.centery - 18))
        )
        self._board_layer.blit(
            sub_s, sub_s.get_rect(center=(card.centerx, card.centery + 22))
        )
