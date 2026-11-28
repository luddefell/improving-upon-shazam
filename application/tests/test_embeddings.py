import numpy as np

from song_detective.embeddings import EMBEDDING_MODEL_NAME, embedding_similarity, extract_embedding
from song_detective.model_adapters import (
    SEMANTIC_MODEL_NAME,
    clue_semantic_embedding,
    semantic_model_status,
    semantic_similarity,
    track_semantic_embedding,
)


def test_extract_embedding_is_normalized_and_named():
    sample_rate = 8000
    time = np.linspace(0, 1, sample_rate, endpoint=False)
    samples = np.sin(2 * np.pi * 440 * time).astype(np.float32)

    embedding = extract_embedding(samples, sample_rate)

    assert EMBEDDING_MODEL_NAME == "spectral-stat-v1"
    assert len(embedding) == 12
    assert embedding_similarity(embedding, embedding) == 1.0


def test_embedding_similarity_handles_missing_values():
    assert embedding_similarity(None, [1.0, 0.0]) is None
    assert embedding_similarity([1.0], [1.0, 0.0]) is None


def test_semantic_bridge_embeds_clues_and_track_profiles():
    sample_rate = 8000
    time = np.linspace(0, 1, sample_rate, endpoint=False)
    samples = np.sin(2 * np.pi * 440 * time).astype(np.float32)
    metadata = {
        "artist": "Example Artist",
        "title": "Sad Piano Ballad",
        "display_title": "Example Artist - Sad Piano Ballad",
    }

    track_embedding = track_semantic_embedding(metadata, samples, sample_rate)
    clue_embedding = clue_semantic_embedding({"memory": "sad piano song"})

    assert SEMANTIC_MODEL_NAME == "semantic-hash-baseline-v2"
    assert semantic_model_status()["available"] is True
    assert len(track_embedding) == 96
    assert clue_embedding is not None
    assert semantic_similarity(clue_embedding, track_embedding) is not None
