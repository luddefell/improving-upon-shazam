#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import shutil
import sys

REQUIRED_MODULES = [
    "fastapi",
    "uvicorn",
    "numpy",
    "scipy",
]


def main() -> None:
    missing = [module for module in REQUIRED_MODULES if importlib.util.find_spec(module) is None]
    print(f"Python: {sys.executable}")
    print(f"ffmpeg: {shutil.which('ffmpeg') or 'missing'}")
    if missing:
        print("Missing Python modules:")
        for module in missing:
            print(f"- {module}")
        raise SystemExit(1)
    print("Required Python modules: ok")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required for robust MP3 decoding.")


if __name__ == "__main__":
    main()
