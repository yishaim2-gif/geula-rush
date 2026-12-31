"""Cross-platform helper script to compile Geula Rush with PyInstaller."""

from __future__ import annotations

import os
import subprocess
import sys


def main() -> int:
    root = os.path.dirname(os.path.abspath(__file__))
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "GeulaRush",
        "--paths",
        root,
        "--collect-submodules",
        "src",
        os.path.join(root, "main.py"),
    ]
    print("Running:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=root)
    if res.returncode == 0:
        ext = ".exe" if sys.platform.startswith("win") else ""
        print(f"\nBuild succeeded! Output: {os.path.join(root, 'dist', 'GeulaRush' + ext)}")
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
