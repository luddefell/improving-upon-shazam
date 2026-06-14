#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from song_detective.catalog import list_tracks  # noqa: E402
from song_detective.demo import make_demo_clip  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a short mystery clip from an indexed catalog song.")
    parser.add_argument("--track", default="Rolling in the Deep", help="Substring to choose the source track.")
    parser.add_argument("--start", type=float, default=35.0, help="Start offset in seconds.")
    parser.add_argument("--duration", type=float, default=12.0, help="Clip duration in seconds.")
    args = parser.parse_args()

    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required to generate demo clips.")

    track = _pick_track(args.track)
    output = make_demo_clip(track, start=args.start, duration=args.duration)
    print(output)


def _pick_track(query: str) -> dict:
    tracks = list_tracks()
    query_lower = query.lower()
    for track in tracks:
        haystack = " ".join(
            [
                track.get("display_title", ""),
                track.get("title", ""),
                track.get("artist", ""),
                track.get("filename", ""),
            ]
        ).lower()
        if query_lower in haystack:
            return track
    if not tracks:
        raise SystemExit("No indexed tracks found. Run scripts/index_catalog.py first.")
    return tracks[0]


if __name__ == "__main__":
    main()
