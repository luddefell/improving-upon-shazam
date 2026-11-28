from pathlib import Path

from song_detective import cases


def test_case_records_persist_and_accept_clues(tmp_path, monkeypatch):
    case_path = tmp_path / "cases.json"
    monkeypatch.setattr(cases, "CASES_PATH", case_path)
    monkeypatch.setattr(cases, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cases, "rank_catalog_by_clues", lambda clue_values, matches, limit=5: [])

    result = {
        "status": "uncertain",
        "clip_fingerprints": 12,
        "matches": [
            {
                "track_id": "track-1",
                "title": "Example Song",
                "display_title": "Example Artist - Example Song",
                "filename": "Example Song.mp3",
                "confidence": 0.42,
            }
        ],
    }
    record = cases.create_case_record(
        case_id="case-1",
        upload_path=Path("/tmp/example.mp3"),
        original_filename="example.mp3",
        result=result,
    )

    assert record["case_id"] == "case-1"
    assert record["orchestration"]["active_stages"] == ["classic_fingerprint_match"]
    assert cases.get_case_record("case-1")["matches"][0]["title"] == "Example Song"

    updated = cases.add_case_clues(
        "case-1",
        {
            "memory": "chorus melody",
            "mood": "sad",
            "era": "2010s",
            "lyrics": "hello from",
        },
    )

    assert updated is not None
    assert updated["clues"][0]["values"]["memory"] == "chorus melody"
    assert updated["orchestration"]["active_stages"] == [
        "classic_fingerprint_match",
        "metadata_clue_rerank",
        "semantic_clue_retrieval",
    ]
    assert updated["clue_suggestions"][0]["title"] == "Example Song"
    assert updated["clue_suggestions"][0]["score"] > 0
    summaries = cases.list_case_records()
    assert summaries[0]["top_match"] == "Example Artist - Example Song"
    assert summaries[0]["clue_count"] == 1
