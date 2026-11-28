#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from song_detective.catalog import build_catalog_index, current_index_limit, list_tracks, match_clip, producer_lens  # noqa: E402
from song_detective.cases import add_case_clues, create_case_record, load_cases, save_cases  # noqa: E402
from song_detective.demo import make_demo_clip  # noqa: E402

SMOKE_CASE_ID = "smoke-mvp-case"


def main() -> None:
    catalog = build_catalog_index(max_tracks=current_index_limit(), progress=False)
    tracks = list_tracks()
    if not tracks:
        raise SystemExit("No indexed tracks available.")
    target = _pick_demo_track(tracks)
    clip_path = make_demo_clip(target)
    result = match_clip(clip_path, top_k=3)
    if not result["matches"]:
        raise SystemExit("Smoke match produced no candidates.")
    top = result["matches"][0]
    if top["track_id"] != target["id"]:
        raise SystemExit(f"Expected {target['title']} but got {top['title']}")
    record = create_case_record(SMOKE_CASE_ID, clip_path, clip_path.name, result)
    updated = add_case_clues(
        SMOKE_CASE_ID,
        {
            "memory": target["title"],
            "mood": "known catalog recording",
            "era": "",
            "lyrics": target["title"],
        },
    )
    lens = producer_lens(top["track_id"])
    _cleanup_smoke_case()
    print(f"Indexed tracks: {catalog['track_count']} of {catalog['training_track_total']}")
    print(f"Demo clip: {clip_path.name}")
    print(f"Top match: {top.get('display_title', top['title'])} ({top['confidence']})")
    suggestion = updated["clue_suggestions"][0]
    print(f"Clue suggestion: {suggestion.get('display_title', suggestion['title'])} ({suggestion['score']})")
    print(f"Lens: BPM {lens['bpm_estimate']}, key {lens['key_estimate']}")


def _pick_demo_track(tracks: list[dict]) -> dict:
    for track in tracks:
        if "Rolling in the Deep" in track.get("display_title", track["title"]):
            return track
    return tracks[0]


def _cleanup_smoke_case() -> None:
    cases = load_cases()
    if SMOKE_CASE_ID in cases:
        cases.pop(SMOKE_CASE_ID)
        save_cases(cases)


if __name__ == "__main__":
    main()
