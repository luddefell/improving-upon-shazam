from song_detective.orchestration import orchestration_summary, rank_candidates


def test_rank_candidates_exposes_future_model_slots():
    ranked = rank_candidates(
        [
            {
                "track_id": "track-1",
                "artist": "Example Artist",
                "title": "Example Song",
                "display_title": "Example Artist - Example Song",
                "filename": "Example Artist - Example Song.mp3",
                "confidence": 0.5,
                "embedding_score": 0.75,
                "semantic_clue_score": 0.6,
                "semantic_model": "semantic-hash-clap-bridge-v1",
            }
        ],
        clue_values={"memory": "example chorus", "lyrics": "song"},
    )

    assert ranked[0]["track_id"] == "track-1"
    assert ranked[0]["fingerprint_score"] == 0.5
    assert ranked[0]["clue_score"] > 0
    assert ranked[0]["embedding_score"] == 0.75
    assert ranked[0]["transformation_score"] is None
    assert ranked[0]["semantic_clue_score"] == 0.6
    assert ranked[0]["semantic_model"] == "semantic-hash-clap-bridge-v1"
    assert ranked[0]["orchestration_version"]
    assert any("Semantic clue retrieval" in line for line in ranked[0]["evidence"])


def test_orchestration_summary_tracks_active_and_pending_stages():
    baseline = orchestration_summary()
    with_clues = orchestration_summary({"memory": "example chorus"}, matches=[{"embedding_score": 0.75}])

    assert baseline["active_stages"] == ["classic_fingerprint_match"]
    assert with_clues["active_stages"] == [
        "classic_fingerprint_match",
        "deterministic_audio_baseline",
        "metadata_clue_rerank",
        "semantic_clue_retrieval",
    ]
    assert "mert_music_representation_similarity" in with_clues["implemented_model_stages"]
    assert "muq_music_representation_similarity" in with_clues["implemented_model_stages"]
    assert "clap_audio_language_similarity" in with_clues["implemented_model_stages"]
    assert with_clues["pending_model_stages"] == []
    assert "pretrained_clap_semantic_clue_retrieval" not in with_clues["pending_model_stages"]
    assert with_clues["weights"]["embedding"] > 0
    assert with_clues["weights"]["semantic_clue"] > 0
