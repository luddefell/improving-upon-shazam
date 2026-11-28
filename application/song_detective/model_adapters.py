from __future__ import annotations

import hashlib
import os
import re
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from .embeddings import embedding_similarity
from .music_models import (
    active_audio_embedding,
    active_model_embeddings,
    active_model_dimensions,
    active_model_name,
    active_text_embedding,
    fused_embedding,
    model_registry,
    profile_from_model_embeddings,
    using_clap,
)

SEMANTIC_MODEL_NAME = "semantic-hash-baseline-v2"
SEMANTIC_DIMENSIONS = 96
SEMANTIC_PROVIDER = os.getenv("SONG_DETECTIVE_SEMANTIC_PROVIDER", "local").strip().lower() or "local"
CLAP_TARGET_MODEL = os.getenv("SONG_DETECTIVE_CLAP_MODEL", "laion-clap")

STOP_WORDS = {
    "the",
    "and",
    "with",
    "feat",
    "from",
    "that",
    "this",
    "song",
    "track",
    "music",
    "remember",
    "maybe",
}

SYNONYMS = {
    "sad": ["melancholy", "emotional", "ballad", "slow"],
    "happy": ["bright", "upbeat", "dance", "pop"],
    "party": ["dance", "upbeat", "high-energy", "club"],
    "club": ["dance", "upbeat", "electronic", "high-energy"],
    "piano": ["ballad", "warm", "acoustic"],
    "guitar": ["rock", "acoustic", "warm"],
    "female": ["vocal", "pop"],
    "male": ["vocal", "pop"],
    "fast": ["up-tempo", "dance"],
    "slow": ["slow-burn", "ballad"],
    "bright": ["upbeat", "pop", "dance"],
    "warm": ["acoustic", "ballad", "restrained"],
}


@dataclass(frozen=True)
class ModelStatus:
    name: str
    provider: str
    available: bool
    role: str
    dimensions: int | None = None
    reason: str | None = None
    target_model: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {key: value for key, value in asdict(self).items() if value is not None}


def audio_embedding(samples: np.ndarray, sample_rate: int) -> list[float]:
    return active_audio_embedding(samples, sample_rate)


def audio_model_embeddings(samples: np.ndarray, sample_rate: int) -> dict[str, list[float]]:
    return active_model_embeddings(samples, sample_rate)


def fuse_model_embeddings(embeddings: dict[str, list[float]]) -> list[float]:
    return fused_embedding(embeddings)


def audio_similarity(query: list[float] | None, candidate: list[float] | None) -> float | None:
    return embedding_similarity(query, candidate)


def audio_embedding_model_status() -> dict[str, Any]:
    registry = model_registry()
    if registry["ensemble"]["active_models"]:
        return {
            "name": registry["ensemble"]["name"],
            "provider": "MERT + MuQ + CLAP late-fusion ensemble",
            "available": True,
            "active": True,
            "state": "ready-to-load",
            "role": "multi-model music representation learning",
            "dimensions": registry["ensemble"]["dimensions"],
            "models": registry["ensemble"]["active_models"],
        }
    return ModelStatus(
        name=active_model_name(),
        provider="deterministic-signal-baseline",
        available=True,
        role="non-neural fallback for audio similarity",
        dimensions=active_model_dimensions(),
        reason=registry["runtime"].get("reason"),
        target_model=registry["runtime"]["model_id"],
    ).to_dict()


def semantic_model_status() -> dict[str, Any]:
    registry = model_registry()
    clap = next((model for model in registry["models"] if model["key"] == "clap"), None)
    if clap and clap["active"]:
        return clap
    return ModelStatus(
        name=SEMANTIC_MODEL_NAME,
        provider="local-clap-compatible-fallback",
        available=True,
        role="semantic clue retrieval bridge",
        dimensions=SEMANTIC_DIMENSIONS,
        target_model=CLAP_TARGET_MODEL,
    ).to_dict()


def track_semantic_embedding(
    metadata: dict[str, str],
    samples: np.ndarray,
    sample_rate: int,
    audio_vector: list[float] | None = None,
    model_embeddings: dict[str, list[float]] | None = None,
) -> list[float]:
    if using_clap() and model_embeddings and model_embeddings.get("clap"):
        return model_embeddings["clap"]
    tokens = _metadata_tokens(metadata)
    tokens.extend(_audio_descriptor_tokens(samples, sample_rate))
    return _hashed_embedding(tokens, SEMANTIC_DIMENSIONS)


def clue_semantic_embedding(clue_values: dict[str, Any] | None) -> list[float] | None:
    if not clue_values:
        return None
    text = " ".join(str(value).strip() for value in clue_values.values() if str(value).strip())
    neural_embedding = active_text_embedding(text)
    if neural_embedding is not None:
        return neural_embedding
    tokens = []
    for value in clue_values.values():
        tokens.extend(_expand_tokens(_tokens(str(value))))
    if not tokens:
        return None
    return _hashed_embedding(tokens, SEMANTIC_DIMENSIONS)


def semantic_similarity(query: list[float] | None, candidate: list[float] | None) -> float | None:
    return embedding_similarity(query, candidate)


def audio_music_profile(
    embedding: list[float] | None = None,
    model_embeddings: dict[str, list[float]] | None = None,
) -> dict[str, Any] | None:
    del embedding
    return profile_from_model_embeddings(model_embeddings)


def model_similarity_scores(
    query: dict[str, list[float]] | None,
    candidate: dict[str, list[float]] | None,
) -> dict[str, float | None]:
    query = query or {}
    candidate = candidate or {}
    return {
        key: audio_similarity(query.get(key), candidate.get(key))
        for key in ("mert", "muq", "clap")
    }


def _metadata_tokens(metadata: dict[str, str]) -> list[str]:
    raw = " ".join(
        str(metadata.get(field, ""))
        for field in ("artist", "title", "display_title", "filename")
    )
    return _expand_tokens(_tokens(raw))


def _audio_descriptor_tokens(samples: np.ndarray, sample_rate: int) -> list[str]:
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size == 0:
        return []
    energy = float(np.mean(np.abs(samples)))
    zero_crossings = float(np.mean(samples[1:] * samples[:-1] < 0)) if samples.size > 1 else 0.0
    spectrum = np.abs(np.fft.rfft(samples[: min(samples.size, sample_rate * 20)])).astype(np.float32)
    frequencies = np.fft.rfftfreq(max(1, min(samples.size, sample_rate * 20)), d=1.0 / sample_rate)
    total = float(np.maximum(spectrum.sum(), 1e-8))
    brightness = float(spectrum[frequencies > 2500].sum() / total) if spectrum.size else 0.0
    tokens = []
    tokens.append("high-energy" if energy > 0.11 else "restrained")
    tokens.append("bright" if brightness > 0.42 else "warm")
    if zero_crossings > 0.07:
        tokens.extend(["upbeat", "dance"])
    elif zero_crossings < 0.025:
        tokens.extend(["slow", "ballad"])
    else:
        tokens.append("mid-tempo")
    return _expand_tokens(tokens)


def _tokens(value: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-z0-9]+", value.lower())
        if len(token) > 2 and token not in STOP_WORDS
    ]


def _expand_tokens(tokens: list[str]) -> list[str]:
    expanded = list(tokens)
    for token in tokens:
        expanded.extend(SYNONYMS.get(token, []))
    return expanded


def _hashed_embedding(tokens: list[str], dimensions: int) -> list[float]:
    vector = np.zeros(dimensions, dtype=np.float32)
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-8:
        return [0.0] * dimensions
    return (vector / norm).round(6).tolist()
