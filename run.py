"""Direct launcher script allowing ``python run.py`` without installation."""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parent / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from snakemini.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
