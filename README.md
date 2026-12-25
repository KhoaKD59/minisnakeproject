# Snakemini Studio — Dual-Engine Autonomous Snake AI

A modern, headless-capable Python & Pygame autonomous Snake laboratory built around a clean `src/` domain/AI/UI architecture, featuring a **Topological Hamiltonian A\*** engine (guaranteed `400 / 400` full-board completion without late-game livelocks), a **Freeform A\*** heuristic engine, and a **connected-ribbon Studio UI**.

![Snakemini Studio preview](assets/preview.png)

## Key Features & Architecture

- **Dual-Engine Navigation (`[M]` to switch live)**:
  - **Topological A\*** *(default)*: Aligns the serpent to a closed serpentine Hamiltonian ring and searches monotonic forward chord shortcuts via A\* within a progressive skip budget—accelerating across open board space early on and sweeping cleanly to `400 / 400` full-board completion.
  - **Freeform A\***: Shortest-path search paired with virtual multi-apple eating simulation, exact empty-tile Flood-Fill (`BFS`), endgame completion detection, and food-aware tail coiling.
- **Connected-Ribbon Renderer**: Draws smooth continuous capsules bridging only consecutive segments (`24 px` ribbon width inside `32 px` tiles), leaving crisp `8 px` dark channels between parallel coils so body topology stays unmistakable even near full-board occupancy.
- **Pause-Safe, FPS-Invariant Simulation Clock**: Food TTL (`3.0s`) and survival time advance strictly with deterministic simulation steps (`1 / 15s` per tick), freezing cleanly on Pause while display presets (`8` to `140 FPS`) control playback speed without distorting difficulty.
- **Zero-Pygame Domain & AI Core**: `snakemini.domain`, `snakemini.ai`, and `snakemini.engine` have zero `pygame` imports and run cleanly in headless environments.

## AI Architecture Pipeline

![Snakemini Studio AI architecture pipeline](assets/architecture_pipeline.png)

## Project Architecture

```text
snakemini/
├── assets/
│   ├── architecture_pipeline.png  # Dual-Engine AI architecture diagram
│   └── preview.png                # Studio UI preview
├── src/
│   └── snakemini/
│       ├── __init__.py            # Headless-safe exports + lazy UI import
│       ├── __main__.py            # `python -m snakemini` entry point
│       ├── settings.py            # Frozen dataclass arena & speed config
│       ├── engine.py              # Headless `ArenaSession` & `Telemetry`
│       ├── domain/
│       │   ├── types.py           # `EngineMode`, `TacticalStage`, `MovePlan`
│       │   ├── serpent.py         # `SimClock` & cycle-aware `Serpent`
│       │   └── apple_spawner.py   # `TimedApple` & `AppleField`
│       ├── ai/
│       │   ├── pathfinder.py      # `GridGraph` (closed-set A* & Flood-Fill)
│       │   ├── hamiltonian.py     # `SerpentineCycle` & chord-shortcut A*
│       │   └── navigator.py       # `DualEngineNavigator`
│       └── ui/
│           ├── theme.py           # `1040×720` Warm Obsidian Studio palette
│           ├── renderer.py        # Top bar, telemetry dock, ribbon renderer
│           └── app.py             # `ArenaApp` event & playback loop
├── tests/
│   ├── test_domain.py             # Clock, spawner, serpent, zero-Pygame import
│   ├── test_ai_engines.py         # Pathfinder, cycle, Freeform & 400/400 E2E
│   └── test_ui_headless.py        # Dummy-SDL UI rendering & hitbox clicks
├── LICENSE
├── pyproject.toml
├── requirements.txt
└── run.py                         # Zero-install launcher (`python run.py`)
```

## Installation & Launch

```powershell
# Using Python 3.10+ (Python 3.12 recommended on Windows for prebuilt pygame wheels)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Run the Studio UI:

```powershell
snakemini
# or:
python -m snakemini
python run.py
```

## Controls

| Key / Control | Action |
|---|---|
| `Space` / `Pause` | Pause or resume simulation (freezes clock & apple TTL) |
| `R` / `Reset` | Start a new run |
| `M` / `Engine` | Switch live between `Topological A*` and `Freeform A*` |
| `P` / `Route` | Toggle planned path preview overlay |
| `G` / `Cycle` | Toggle faint Hamiltonian cycle guide overlay |
| `1`–`5` / `Left` / `Right` | Select playback speed (`8`, `15`, `30`, `60`, `140 FPS`) |
| `Esc` | Exit cleanly |

## Run Tests

```powershell
# Full suite (including headless SDL dummy UI tests)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Pure headless domain + AI tests without Pygame installed
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

## Author & License

Created by **Louis Đăng Khoa**. Released under the [MIT License](LICENSE).
