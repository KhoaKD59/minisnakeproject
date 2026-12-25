"""Module entry point for ``python -m snakemini``."""

from __future__ import annotations


def main() -> None:
    """Launch the Snakemini Studio application."""
    from .ui import ArenaApp

    ArenaApp().run()


if __name__ == "__main__":
    main()
