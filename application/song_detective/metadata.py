from __future__ import annotations

from pathlib import Path


def parse_track_metadata(path: Path) -> dict:
    stem = path.stem.strip()
    artist = ""
    title = stem
    if " - " in stem:
        artist, title = stem.split(" - ", 1)
        artist = artist.strip()
        title = title.strip()
    return {
        "artist": artist,
        "title": title or stem,
        "display_title": f"{artist} - {title}" if artist else title,
    }
