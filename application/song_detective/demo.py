from __future__ import annotations

import subprocess
from pathlib import Path

from .config import DATA_DIR

DEMO_CLIP_DIR = DATA_DIR / "demo_clips"


def make_demo_clip(track: dict, start: float = 35.0, duration: float = 12.0) -> Path:
    DEMO_CLIP_DIR.mkdir(parents=True, exist_ok=True)
    output = DEMO_CLIP_DIR / f"{safe_name(track.get('display_title', track['title']))}-clip.mp3"
    completed = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            str(start),
            "-t",
            str(duration),
            "-i",
            track["path"],
            "-acodec",
            "libmp3lame",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "Could not create demo clip.")
    return output


def safe_name(value: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"-", "_"} else "-" for char in value)
    return "-".join(part for part in cleaned.split("-") if part)[:96] or "demo"
