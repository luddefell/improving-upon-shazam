from __future__ import annotations

import pickle
import uuid
from collections import defaultdict
from pathlib import Path

from .audio import duration_seconds, decode_audio
from .config import DATA_DIR, INDEX_PATH, SUPPORTED_AUDIO_SUFFIXES, WORKSPACE_ROOT
from .fingerprint import extract_fingerprints, match_fingerprints
from .lens import analyze_track


def discover_training_tracks(root: Path = WORKSPACE_ROOT) -> list[Path]:
    return sorted(
        path
        for path in root.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO_SUFFIXES
    )


def build_catalog_index(
    root: Path = WORKSPACE_ROOT,
    limit_seconds: float | None = 18,
    max_tracks: int | None = 24,
    progress: bool = False,
) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tracks = []
    errors = []
    hash_index: dict[str, list[tuple[str, int]]] = defaultdict(list)
    discovered = discover_training_tracks(root)
    selected = discovered[:max_tracks] if max_tracks else discovered

    for index, path in enumerate(selected, start=1):
        if progress:
            print(f"[{index}/{len(selected)}] indexing {path.name}", flush=True)
        track_id = str(uuid.uuid5(uuid.NAMESPACE_URL, str(path.resolve())))
        try:
            sample_rate, samples = decode_audio(path, max_seconds=limit_seconds)
            fingerprints = extract_fingerprints(samples, sample_rate)
        except Exception as exc:
            errors.append({"filename": path.name, "error": str(exc)})
            continue
        for fp in fingerprints:
            hash_index[fp.hash].append((track_id, fp.time_bin))
        tracks.append(
            {
                "id": track_id,
                "title": path.stem,
                "filename": path.name,
                "path": str(path.resolve()),
                "duration_seconds": duration_seconds(path),
                "fingerprints": len(fingerprints),
            }
        )

    payload = {
        "tracks": tracks,
        "errors": errors,
        "hash_index": dict(hash_index),
        "track_count": len(tracks),
        "training_track_total": len(discovered),
        "indexed_track_limit": max_tracks,
        "indexed_seconds_per_track": limit_seconds,
        "hash_count": len(hash_index),
    }
    with INDEX_PATH.open("wb") as handle:
        pickle.dump(payload, handle)
    return payload


def load_catalog_index() -> dict:
    if not INDEX_PATH.exists():
        return build_catalog_index()
    with INDEX_PATH.open("rb") as handle:
        catalog = pickle.load(handle)
    if catalog.get("track_count", 0) == 0:
        return build_catalog_index()
    return catalog


def list_tracks() -> list[dict]:
    return load_catalog_index()["tracks"]


def match_clip(path: Path, top_k: int = 5) -> dict:
    catalog = load_catalog_index()
    sample_rate, samples = decode_audio(path, max_seconds=18)
    clip_fingerprints = extract_fingerprints(samples, sample_rate)
    track_lookup = {track["id"]: track for track in catalog["tracks"]}
    matches = []
    for result in match_fingerprints(clip_fingerprints, catalog["hash_index"])[:top_k]:
        track = track_lookup[result["track_id"]]
        matches.append(
            {
                **result,
                "title": track["title"],
                "filename": track["filename"],
                "duration_seconds": track["duration_seconds"],
                "evidence": [
                    f"{result['aligned_hashes']} hashes agree on one time offset.",
                    f"{result['raw_hash_hits']} total hash hits in the catalog track.",
                    f"{round(result['offset_agreement'] * 100, 1)}% of hits support the strongest alignment.",
                ],
            }
        )
    return {
        "clip_fingerprints": len(clip_fingerprints),
        "matches": matches,
        "status": "match_found" if matches and matches[0]["confidence"] >= 0.55 else "uncertain",
    }


def producer_lens(track_id: str) -> dict:
    catalog = load_catalog_index()
    for track in catalog["tracks"]:
        if track["id"] == track_id:
            return analyze_track(Path(track["path"]))
    raise KeyError(track_id)
