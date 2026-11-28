from __future__ import annotations

import re
from collections import Counter
from typing import Any


FINGERPRINT_WEIGHT = 0.32
CLUE_WEIGHT = 0.06
EMBEDDING_WEIGHT = 0.46
SEMANTIC_CLUE_WEIGHT = 0.16
BASELINE_FINGERPRINT_WEIGHT = 0.60
BASELINE_CLUE_WEIGHT = 0.12
BASELINE_EMBEDDING_WEIGHT = 0.12
BASELINE_SEMANTIC_CLUE_WEIGHT = 0.16
FALLBACK_FINGERPRINT_WEIGHT = 0.72
FALLBACK_CLUE_WEIGHT = 0.16
FALLBACK_SEMANTIC_CLUE_WEIGHT = 0.12
ORCHESTRATION_VERSION = "1.0.0-model-first"
IMPLEMENTED_MODEL_STAGES = [
    "mert_music_representation_similarity",
    "muq_music_representation_similarity",
    "clap_audio_language_similarity",
]
PENDING_MODEL_STAGES: list[str] = []


def orchestration_summary(clue_values: dict[str, Any] | None = None, matches: list[dict[str, Any]] | None = None) -> dict:
    clue_active = bool(clue_values and any(str(value).strip() for value in clue_values.values()))
    active_stages = ["classic_fingerprint_match"]
    embedding_active = bool(matches and any(match.get("embedding_score") is not None for match in matches))
    foundation_active = bool(matches and any(_is_foundation_model(match) for match in matches))
    if embedding_active:
        active_stages.append("foundation_music_ensemble_similarity" if foundation_active else "deterministic_audio_baseline")
    if clue_active:
        active_stages.append("metadata_clue_rerank")
        active_stages.append("semantic_clue_retrieval")
    return {
        "version": ORCHESTRATION_VERSION,
        "active_stages": active_stages,
        "implemented_model_stages": IMPLEMENTED_MODEL_STAGES,
        "pending_model_stages": PENDING_MODEL_STAGES,
        "ranking_policy": "model-first" if foundation_active else "identification-first fallback",
        "weights": {
            "fingerprint": FINGERPRINT_WEIGHT if foundation_active else BASELINE_FINGERPRINT_WEIGHT,
            "metadata_clue": CLUE_WEIGHT if foundation_active else BASELINE_CLUE_WEIGHT,
            "embedding": (EMBEDDING_WEIGHT if foundation_active else BASELINE_EMBEDDING_WEIGHT) if embedding_active else 0.0,
            "transformation": 0.0,
            "semantic_clue": (SEMANTIC_CLUE_WEIGHT if foundation_active else BASELINE_SEMANTIC_CLUE_WEIGHT) if clue_active else 0.0,
        },
    }


def rank_candidates(matches: list[dict[str, Any]], clue_values: dict[str, Any] | None = None, limit: int = 5) -> list[dict]:
    """Fuse current MVP signals while leaving slots for future embedding models."""
    clue_tokens = _tokens(" ".join(str(value) for value in (clue_values or {}).values()))
    ranked = []

    for match in matches:
        fingerprint_score = float(match.get("confidence", 0.0))
        clue_score = _candidate_clue_score(match, clue_tokens) if clue_tokens else 0.0
        embedding_score = _optional_float(match.get("embedding_score"))
        transformation_score = None
        semantic_clue_score = _optional_float(match.get("semantic_clue_score"))
        foundation_active = _is_foundation_model(match)
        final_score = _weighted_score(
            fingerprint_score=fingerprint_score,
            clue_score=clue_score,
            embedding_score=embedding_score,
            transformation_score=transformation_score,
            semantic_clue_score=semantic_clue_score,
            foundation_active=foundation_active,
        )
        if final_score <= 0:
            continue
        ranked.append(
            {
                "track_id": match.get("track_id"),
                "title": match.get("title"),
                "display_title": match.get("display_title", match.get("title")),
                "fingerprint_score": round(fingerprint_score, 4),
                "clue_score": round(clue_score, 4),
                "embedding_score": embedding_score,
                "transformation_score": transformation_score,
                "semantic_clue_score": semantic_clue_score,
                "semantic_model": match.get("semantic_model"),
                "embedding_model": match.get("embedding_model"),
                "score": round(final_score, 4),
                "evidence": _evidence(clue_score, fingerprint_score, embedding_score, semantic_clue_score),
                "source": match.get("source") or _source(fingerprint_score, clue_score, semantic_clue_score),
                "orchestration_version": ORCHESTRATION_VERSION,
            }
        )

    return sorted(ranked, key=lambda item: item["score"], reverse=True)[:limit]


def _weighted_score(
    *,
    fingerprint_score: float,
    clue_score: float,
    embedding_score: float | None,
    transformation_score: float | None,
    semantic_clue_score: float | None,
    foundation_active: bool,
) -> float:
    del transformation_score
    if embedding_score is None:
        return min(
            0.99,
            clue_score * FALLBACK_CLUE_WEIGHT
            + fingerprint_score * FALLBACK_FINGERPRINT_WEIGHT
            + (semantic_clue_score or 0.0) * FALLBACK_SEMANTIC_CLUE_WEIGHT,
        )
    if foundation_active:
        return min(
            0.99,
            clue_score * CLUE_WEIGHT
            + fingerprint_score * FINGERPRINT_WEIGHT
            + embedding_score * EMBEDDING_WEIGHT
            + (semantic_clue_score or 0.0) * SEMANTIC_CLUE_WEIGHT,
        )
    return min(
        0.99,
        clue_score * BASELINE_CLUE_WEIGHT
        + fingerprint_score * BASELINE_FINGERPRINT_WEIGHT
        + embedding_score * BASELINE_EMBEDDING_WEIGHT
        + (semantic_clue_score or 0.0) * BASELINE_SEMANTIC_CLUE_WEIGHT,
    )


def _candidate_clue_score(match: dict[str, Any], clue_tokens: list[str]) -> float:
    candidate_tokens = _tokens(
        " ".join(
            str(match.get(field, ""))
            for field in ("title", "artist", "display_title", "filename")
        )
    )
    return _weighted_overlap(clue_tokens, candidate_tokens)


def _tokens(value: str) -> list[str]:
    stop_words = {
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
    }
    return [
        token
        for token in re.findall(r"[a-z0-9]+", value.lower())
        if len(token) > 2 and token not in stop_words
    ]


def _weighted_overlap(clue_tokens: list[str], candidate_tokens: list[str]) -> float:
    if not clue_tokens or not candidate_tokens:
        return 0.0
    clue_counts = Counter(clue_tokens)
    candidate_counts = Counter(candidate_tokens)
    hits = sum(min(count, candidate_counts[token]) for token, count in clue_counts.items())
    return hits / max(sum(clue_counts.values()), 1)


def _evidence(
    clue_score: float,
    fingerprint_score: float,
    embedding_score: float | None,
    semantic_clue_score: float | None,
) -> list[str]:
    evidence = [f"Fingerprint candidate confidence contributes {round(fingerprint_score * 100)}%."]
    if clue_score:
        evidence.append(f"Text clues overlap with catalog metadata at {round(clue_score * 100)}%.")
    else:
        evidence.append("No direct metadata clue overlap.")
    if embedding_score is not None:
        evidence.append(f"Music representation similarity contributes {round(embedding_score * 100)}%.")
    if semantic_clue_score is not None:
        evidence.append(f"Semantic clue retrieval contributes {round(semantic_clue_score * 100)}%.")
    else:
        evidence.append("Semantic clue retrieval was unavailable for this candidate.")
    return evidence


def _source(fingerprint_score: float, clue_score: float, semantic_clue_score: float | None) -> str:
    signals = []
    if fingerprint_score:
        signals.append("fingerprint")
    if clue_score:
        signals.append("metadata-clues")
    if semantic_clue_score is not None:
        signals.append("semantic-clues")
    return "+".join(signals) or "unknown"


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_foundation_model(match: dict[str, Any]) -> bool:
    model = str(match.get("embedding_model") or match.get("semantic_model") or "").lower()
    return any(name in model for name in ("clap", "mert", "muq")) and "baseline" not in model and "bridge" not in model
