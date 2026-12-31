"""Entry point for Geula Rush: Erev Shabbat (and PyInstaller build target)."""

from __future__ import annotations

import os
import sys


def _ensure_src_path() -> None:
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    if base not in sys.path:
        sys.path.insert(0, base)


def main() -> None:
    _ensure_src_path()
    from src.game import Game

    game = Game()
    game.run()


if __name__ == "__main__":
    main()
