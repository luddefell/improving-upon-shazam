#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from song_detective.catalog import build_catalog_index, current_index_limit, list_tracks, match_clip  # noqa: E402
from song_detective.demo import DEMO_CLIP_DIR, make_demo_clip  # noqa: E402


def main() -> None:
    build_catalog_index(max_tracks=current_index_limit(), progress=False)
    target = _pick_demo_track(list_tracks())
    known_clip = make_demo_clip(target)
    known_result = match_clip(known_clip, top_k=3)
    if known_result["status"] != "match_found":
        raise SystemExit(f"Expected match_found for known clip, got {known_result['status']}")

    silence_clip = _make_silence_clip()
    silence_result = match_clip(silence_clip, top_k=3)
    if silence_result["status"] != "no_match":
        raise SystemExit(f"Expected no_match for silence clip, got {silence_result['status']}")

    print(f"Match-found state: {known_result['matches'][0]['display_title']} ({known_result['matches'][0]['confidence']})")
    top_silence = silence_result["matches"][0]["confidence"] if silence_result["matches"] else 0
    print(f"No-match state: silence clip top confidence {top_silence}")


def _pick_demo_track(tracks: list[dict]) -> dict:
    for track in tracks:
        if "Rolling in the Deep" in track.get("display_title", track["title"]):
            return track
    if not tracks:
        raise SystemExit("No indexed tracks found. Run scripts/index_catalog.py first.")
    return tracks[0]


def _make_silence_clip() -> Path:
    DEMO_CLIP_DIR.mkdir(parents=True, exist_ok=True)
    output = DEMO_CLIP_DIR / "silence-no-match.wav"
    wavfile.write(output, 8000, np.zeros(8000 * 6, dtype=np.float32))
    return output


if __name__ == "__main__":
    main()
