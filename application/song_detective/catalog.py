from __future__ import annotations

import pickle
import uuid
from collections import defaultdict
from pathlib import Path

from .audio import duration_seconds, decode_audio
from .config import CATALOG_UPLOAD_DIR, DATA_DIR, INDEX_PATH, MAX_UPLOAD_BYTES, SUPPORTED_AUDIO_SUFFIXES, WORKSPACE_ROOT
from .fingerprint import extract_fingerprints, match_fingerprints
from .lens import analyze_track
from .metadata import parse_track_metadata
from .model_adapters import (
    SEMANTIC_MODEL_NAME,
    audio_embedding,
    audio_embedding_model_status,
    audio_model_embeddings,
    audio_music_profile,
    audio_similarity,
    clue_semantic_embedding,
    fuse_model_embeddings,
    model_similarity_scores,
    semantic_model_status,
    semantic_similarity,
    track_semantic_embedding,
)
from .music_models import model_registry


def discover_training_tracks(root: Path = WORKSPACE_ROOT) -> list[Path]:
    return discover_downloaded_tracks(root) + discover_uploaded_tracks()


def discover_downloaded_tracks(root: Path = WORKSPACE_ROOT) -> list[Path]:
    return sorted(
        path
        for path in root.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO_SUFFIXES
    )


def discover_uploaded_tracks() -> list[Path]:
    if not CATALOG_UPLOAD_DIR.exists():
        return []
    return sorted(
        path
        for path in CATALOG_UPLOAD_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO_SUFFIXES
    )


def select_tracks_for_index(root: Path = WORKSPACE_ROOT, max_tracks: int | None = 24) -> tuple[list[Path], int]:
    downloaded = sorted(
        path
        for path in root.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_AUDIO_SUFFIXES
    )
    uploaded = discover_uploaded_tracks()
    selected_downloaded = downloaded[:max_tracks] if max_tracks else downloaded
    return selected_downloaded + uploaded, len(downloaded) + len(uploaded)


def save_catalog_upload(source, filename: str | None) -> dict:
    CATALOG_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(filename or "track.mp3").suffix.lower()
    if suffix not in SUPPORTED_AUDIO_SUFFIXES:
        raise ValueError(f"Unsupported audio type: {suffix or 'unknown'}")
    safe_stem = _safe_stem(Path(filename or "track").stem)
    destination = CATALOG_UPLOAD_DIR / f"{uuid.uuid4()}-{safe_stem}{suffix}"
    written = 0
    try:
        with destination.open("wb") as handle:
            while chunk := source.read(1024 * 1024):
                written += len(chunk)
                if written > MAX_UPLOAD_BYTES:
                    raise ValueError(f"Audio upload exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
                handle.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return {
        "filename": filename or destination.name,
        "stored_filename": destination.name,
        "path": str(destination.resolve()),
        "duration_seconds": duration_seconds(destination),
    }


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
    selected, discovered_count = select_tracks_for_index(root, max_tracks)

    for index, path in enumerate(selected, start=1):
        if progress:
            print(f"[{index}/{len(selected)}] indexing {path.name}", flush=True)
        track_id = str(uuid.uuid5(uuid.NAMESPACE_URL, str(path.resolve())))
        try:
            sample_rate, samples = decode_audio(path, max_seconds=limit_seconds)
            fingerprints = extract_fingerprints(samples, sample_rate)
            model_embeddings = audio_model_embeddings(samples, sample_rate)
            embedding = fuse_model_embeddings(model_embeddings)
        except Exception as exc:
            errors.append({"filename": path.name, "error": str(exc)})
            continue
        for fp in fingerprints:
            hash_index[fp.hash].append((track_id, fp.time_bin))
        metadata = parse_track_metadata(path)
        tracks.append(
            {
                "id": track_id,
                "artist": metadata["artist"],
                "title": metadata["title"],
                "display_title": metadata["display_title"],
                "filename": path.name,
                "path": str(path.resolve()),
                "source": "uploaded" if CATALOG_UPLOAD_DIR in path.parents else "downloaded",
                "duration_seconds": duration_seconds(path),
                "fingerprints": len(fingerprints),
                "embedding": embedding,
                "model_embeddings": model_embeddings,
                "semantic_embedding": track_semantic_embedding(metadata, samples, sample_rate, embedding, model_embeddings),
                "music_understanding": audio_music_profile(embedding, model_embeddings),
            }
        )

    audio_status = audio_embedding_model_status()
    semantic_status = semantic_model_status()
    payload = {
        "tracks": tracks,
        "errors": errors,
        "hash_index": dict(hash_index),
        "track_count": len(tracks),
        "training_track_total": discovered_count,
        "indexed_track_limit": max_tracks,
        "uploaded_track_count": len(discover_uploaded_tracks()),
        "indexed_seconds_per_track": limit_seconds,
        "hash_count": len(hash_index),
        "embedding_model": audio_status["name"],
        "embedding_count": len([track for track in tracks if track.get("embedding")]),
        "semantic_model": semantic_status["name"],
        "semantic_model_status": semantic_status,
        "semantic_embedding_count": len([track for track in tracks if track.get("semantic_embedding")]),
        "model_adapters": {
            "audio": audio_status,
            "semantic": semantic_status,
        },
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


def current_index_limit(default: int = 24) -> int:
    if not INDEX_PATH.exists():
        return default
    try:
        with INDEX_PATH.open("rb") as handle:
            catalog = pickle.load(handle)
    except Exception:
        return default
    limit = catalog.get("indexed_track_limit")
    return int(limit) if isinstance(limit, int) and limit > 0 else default


def list_tracks() -> list[dict]:
    return load_catalog_index()["tracks"]


def catalog_stats() -> dict:
    catalog = load_catalog_index()
    registry = model_registry()
    runtime_status = audio_embedding_model_status()
    index_size_mb = INDEX_PATH.stat().st_size / (1024 * 1024) if INDEX_PATH.exists() else 0.0
    downloaded_count = sum(1 for track in catalog["tracks"] if track.get("source") == "downloaded")
    uploaded_count = sum(1 for track in catalog["tracks"] if track.get("source") == "uploaded")
    fingerprint_total = sum(int(track.get("fingerprints", 0)) for track in catalog["tracks"])
    embedding_count = sum(1 for track in catalog["tracks"] if track.get("embedding"))
    semantic_embedding_count = sum(1 for track in catalog["tracks"] if track.get("semantic_embedding"))
    return {
        "indexed_tracks": catalog.get("track_count", len(catalog["tracks"])),
        "training_track_total": catalog.get("training_track_total", len(catalog["tracks"])),
        "downloaded_tracks_indexed": downloaded_count,
        "uploaded_tracks_indexed": uploaded_count,
        "uploaded_tracks_available": catalog.get("uploaded_track_count", uploaded_count),
        "indexed_track_limit": catalog.get("indexed_track_limit"),
        "indexed_seconds_per_track": catalog.get("indexed_seconds_per_track"),
        "unique_hashes": catalog.get("hash_count", 0),
        "track_fingerprints": fingerprint_total,
        "embedding_model": catalog.get("embedding_model"),
        "embedding_count": catalog.get("embedding_count", embedding_count),
        "semantic_model": catalog.get("semantic_model"),
        "semantic_model_status": catalog.get("semantic_model_status", semantic_model_status()),
        "semantic_embedding_count": catalog.get("semantic_embedding_count", semantic_embedding_count),
        "model_adapters": catalog.get(
            "model_adapters",
            {
                "audio": audio_embedding_model_status(),
                "semantic": semantic_model_status(),
            },
        ),
        "music_models": registry,
        "active_runtime_model": runtime_status["name"],
        "needs_model_reindex": catalog.get("embedding_model") != runtime_status["name"],
        "index_size_mb": round(index_size_mb, 2),
        "errors": catalog.get("errors", []),
    }


def match_clip(path: Path, top_k: int = 5) -> dict:
    catalog = load_catalog_index()
    sample_rate, samples = decode_audio(path, max_seconds=18)
    clip_fingerprints = extract_fingerprints(samples, sample_rate)
    clip_model_embeddings = audio_model_embeddings(samples, sample_rate)
    clip_embedding = fuse_model_embeddings(clip_model_embeddings)
    clip_profile = audio_music_profile(clip_embedding, clip_model_embeddings)
    track_lookup = {track["id"]: track for track in catalog["tracks"]}
    matches = []
    for result in match_fingerprints(clip_fingerprints, catalog["hash_index"])[:top_k]:
        track = track_lookup[result["track_id"]]
        embedding_score = audio_similarity(clip_embedding, track.get("embedding"))
        per_model_scores = model_similarity_scores(clip_model_embeddings, track.get("model_embeddings"))
        matches.append(
            {
                **result,
                "artist": track.get("artist", ""),
                "title": track["title"],
                "display_title": track.get("display_title", track["title"]),
                "filename": track["filename"],
                "duration_seconds": track["duration_seconds"],
                "embedding_score": embedding_score,
                "model_scores": per_model_scores,
                "mert_score": per_model_scores["mert"],
                "muq_score": per_model_scores["muq"],
                "clap_score": per_model_scores["clap"],
                "embedding_model": catalog.get("embedding_model", audio_embedding_model_status()["name"]),
                "semantic_model": catalog.get("semantic_model", SEMANTIC_MODEL_NAME),
                "music_understanding": track.get("music_understanding"),
                "evidence": [
                    f"{result['aligned_hashes']} hashes agree on one time offset.",
                    f"{result['raw_hash_hits']} total hash hits in the catalog track.",
                    f"{round(result['offset_agreement'] * 100, 1)}% of hits support the strongest alignment.",
                    _embedding_evidence(embedding_score),
                    *_model_evidence(per_model_scores),
                ],
            }
        )
    return {
        "clip_fingerprints": len(clip_fingerprints),
        "clip_embedding_model": audio_embedding_model_status()["name"],
        "semantic_model": catalog.get("semantic_model", SEMANTIC_MODEL_NAME),
        "music_understanding": clip_profile,
        "model_registry": model_registry(),
        "matches": matches,
        "status": classify_match_status(matches),
    }


def rank_catalog_by_clues(clue_values: dict, matches: list[dict] | None = None, limit: int = 5) -> list[dict]:
    from .orchestration import rank_candidates

    clue_embedding = clue_semantic_embedding(clue_values)
    if clue_embedding is None:
        return []

    catalog = load_catalog_index()
    match_lookup = {match.get("track_id"): match for match in (matches or [])}
    candidates = []

    for track in catalog["tracks"]:
        match = match_lookup.get(track["id"], {})
        semantic_score = semantic_similarity(clue_embedding, track.get("semantic_embedding"))
        if semantic_score is None and not match:
            continue
        candidates.append(
            {
                "track_id": track["id"],
                "artist": track.get("artist", ""),
                "title": track["title"],
                "display_title": track.get("display_title", track["title"]),
                "filename": track["filename"],
                "confidence": float(match.get("confidence", 0.0)),
                "embedding_score": match.get("embedding_score"),
                "semantic_clue_score": semantic_score,
                "semantic_model": catalog.get("semantic_model", SEMANTIC_MODEL_NAME),
                "source": "fingerprint+semantic-clues" if match else "semantic-clues",
            }
        )

    return rank_candidates(candidates, clue_values=clue_values, limit=limit)


def producer_lens(track_id: str) -> dict:
    catalog = load_catalog_index()
    for track in catalog["tracks"]:
        if track["id"] == track_id:
            return analyze_track(Path(track["path"]))
    raise KeyError(track_id)


def analyze_music_file(path: Path) -> dict:
    sample_rate, samples = decode_audio(path, max_seconds=18)
    model_embeddings = audio_model_embeddings(samples, sample_rate)
    embedding = fuse_model_embeddings(model_embeddings)
    return {
        "model": audio_embedding_model_status(),
        "embedding_dimensions": len(embedding),
        "model_embeddings": {key: {"dimensions": len(value)} for key, value in model_embeddings.items()},
        "music_understanding": audio_music_profile(embedding, model_embeddings),
        "duration_analyzed_seconds": round(len(samples) / max(sample_rate, 1), 2),
    }


def classify_match_status(matches: list[dict]) -> str:
    if not matches:
        return "no_match"
    confidence = float(matches[0].get("confidence", 0.0))
    if confidence >= 0.55:
        return "match_found"
    if confidence >= 0.2:
        return "uncertain_match"
    return "no_match"


def _safe_stem(value: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"-", "_"} else "-" for char in value)
    cleaned = "-".join(part for part in cleaned.split("-") if part)
    return cleaned[:80] or "track"


def _embedding_evidence(score: float | None) -> str:
    if score is None:
        return "Learned representation similarity was unavailable for this candidate."
    return f"Music representation similarity is {round(score * 100)}%."


def _model_evidence(scores: dict[str, float | None]) -> list[str]:
    labels = {"mert": "MERT", "muq": "MuQ", "clap": "CLAP"}
    return [
        f"{labels[key]} similarity is {round(score * 100)}%."
        for key, score in scores.items()
        if score is not None
    ]
    fuse_model_embeddings,
    model_similarity_scores,
