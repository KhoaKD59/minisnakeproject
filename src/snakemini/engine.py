"""Headless simulation engine and telemetry snapshot controller."""

from __future__ import annotations

from dataclasses import dataclass

from .ai.navigator import DualEngineNavigator
from .domain.apple_spawner import AppleField
from .domain.serpent import Serpent, SimClock
from .domain.types import Coord, EngineMode, IntentKind, MovePlan, TacticalStage
from .settings import ArenaSettings


@dataclass(frozen=True, slots=True)
class Telemetry:
    """Immutable UI-ready state snapshot for the current simulation frame."""

    score: int
    high_score: int
    length: int
    capacity: int
    steps: int
    sim_time: float
    mode: EngineMode
    plan: MovePlan
    paused: bool
    won: bool
    failed: bool


class ArenaSession:
    """Orchestrate serpent movement, apple spawning, and AI tick execution."""

    def __init__(
        self,
        settings: ArenaSettings | None = None,
        mode: EngineMode = EngineMode.TOPOLOGICAL,
    ) -> None:
        self.settings: ArenaSettings = settings or ArenaSettings()
        self.clock: SimClock = SimClock()
        self.navigator: DualEngineNavigator = DualEngineNavigator(self.settings)
        self.mode: EngineMode = mode
        self.high_score: int = 0
        self.paused: bool = False

        order_hint = self.navigator.cycle.order if self.navigator.cycle else None
        self.serpent: Serpent = Serpent.from_spawn(
            self.settings.initial_pos,
            self.settings.initial_length,
            order_hint=order_hint,
        )
        self.apples: AppleField = AppleField(
            cols=self.settings.cols,
            rows=self.settings.rows,
            min_apples=self.settings.min_apples,
            max_apples=self.settings.max_apples,
            ttl=self.settings.apple_ttl,
            clock=self.clock,
        )
        self.score: int = 0
        self.steps: int = 0
        self.won: bool = False
        self.failed: bool = False
        self.last_plan: MovePlan = self._idle_plan()
        self.reset()

    def _idle_plan(self) -> MovePlan:
        stage = self.navigator.stage_for_length(self.settings.initial_length)
        return MovePlan(
            next_cell=None,
            route=(),
            intent=IntentKind.COIL,
            stage=stage,
            summary="Ready to launch",
            reachable_empty=self.settings.capacity - self.settings.initial_length,
            tail_steps=0,
        )

    def reset(self) -> None:
        """Reset clock, serpent, apples, and telemetry for a fresh run."""
        self.high_score = max(self.high_score, self.score)
        self.clock.reset()
        order_hint = self.navigator.cycle.order if self.navigator.cycle else None
        self.serpent = Serpent.from_spawn(
            self.settings.initial_pos,
            self.settings.initial_length,
            order_hint=order_hint,
        )
        self.apples.reset(self.serpent.occupied_all)
        self.score = 0
        self.steps = 0
        self.won = False
        self.failed = False
        self.paused = False
        self.last_plan = self._idle_plan()

    def toggle_pause(self) -> None:
        """Toggle pause state while keeping simulation clock frozen."""
        self.paused = not self.paused

    def toggle_mode(self) -> None:
        """Switch between Topological A* and Freeform A* engines live."""
        self.mode = (
            EngineMode.FREEFORM
            if self.mode == EngineMode.TOPOLOGICAL
            else EngineMode.TOPOLOGICAL
        )

    def _is_legal_step(self, cell: Coord, will_eat: bool) -> bool:
        if not self.navigator.graph.in_bounds(cell):
            return False
        blocked = (
            self.serpent.occupied_all
            if will_eat
            else self.serpent.occupied_without_tail
        )
        return cell not in blocked

    def tick(self) -> None:
        """Advance the simulation by one deterministic step."""
        if self.paused or self.won or self.failed:
            return
        if self.serpent.length >= self.settings.capacity:
            self.won = True
            self.apples.items.clear()
            return

        self.apples.replenish(self.serpent.occupied_all)
        plan = self.navigator.decide(
            self.serpent,
            self.apples.items,
            mode=self.mode,
            step_dt=self.settings.step_dt,
        )
        self.last_plan = plan

        nxt = plan.next_cell
        if nxt is None:
            self.failed = True
            self.serpent.intact = False
            return

        will_eat = nxt in self.apples.positions()
        if not self._is_legal_step(nxt, will_eat):
            self.failed = True
            self.serpent.intact = False
            return

        ate = self.apples.consume(nxt)
        if ate:
            self.score += 1
            self.high_score = max(self.high_score, self.score)

        self.serpent.step(nxt, grow=ate)
        self.steps += 1
        self.clock.advance(self.settings.step_dt)

        if self.serpent.length >= self.settings.capacity:
            self.won = True
            self.apples.items.clear()
            self.last_plan = MovePlan(
                next_cell=None,
                route=(),
                intent=IntentKind.HARVEST,
                stage=TacticalStage.SWEEP,
                summary=f"Perfect {self.settings.capacity}/{self.settings.capacity} clear!",
                reachable_empty=0,
                tail_steps=0,
            )
        else:
            # Prune any apple hitting 0.0s on the new clock and replenish before rendering
            self.apples.replenish(self.serpent.occupied_all)

    def snapshot(self) -> Telemetry:
        """Return an immutable telemetry snapshot for rendering."""
        return Telemetry(
            score=self.score,
            high_score=self.high_score,
            length=self.serpent.length,
            capacity=self.settings.capacity,
            steps=self.steps,
            sim_time=self.clock.now,
            mode=self.mode,
            plan=self.last_plan,
            paused=self.paused,
            won=self.won,
            failed=self.failed,
        )
