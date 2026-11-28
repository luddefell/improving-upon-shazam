from io import BytesIO
from pathlib import Path

from song_detective import catalog


def test_discover_training_tracks_includes_downloads_and_uploads(tmp_path, monkeypatch):
    root = tmp_path / "workspace"
    upload_dir = tmp_path / "uploads"
    root.mkdir()
    upload_dir.mkdir()
    downloaded = root / "Downloaded Song.mp3"
    uploaded = upload_dir / "Uploaded Song.mp3"
    downloaded.write_bytes(b"downloaded")
    uploaded.write_bytes(b"uploaded")
    (root / "notes.txt").write_text("ignore me")

    monkeypatch.setattr(catalog, "CATALOG_UPLOAD_DIR", upload_dir)

    tracks = catalog.discover_training_tracks(root)

    assert tracks == [downloaded, uploaded]


def test_select_tracks_limits_downloads_but_keeps_uploads(tmp_path, monkeypatch):
    root = tmp_path / "workspace"
    upload_dir = tmp_path / "uploads"
    root.mkdir()
    upload_dir.mkdir()
    first = root / "A Song.mp3"
    second = root / "B Song.mp3"
    uploaded = upload_dir / "Uploaded Song.mp3"
    first.write_bytes(b"downloaded")
    second.write_bytes(b"downloaded")
    uploaded.write_bytes(b"uploaded")

    monkeypatch.setattr(catalog, "CATALOG_UPLOAD_DIR", upload_dir)

    selected, total = catalog.select_tracks_for_index(root, max_tracks=1)

    assert selected == [first, uploaded]
    assert total == 3


def test_save_catalog_upload_rejects_unsupported_suffix(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "CATALOG_UPLOAD_DIR", tmp_path)

    with Path(__file__).open("rb") as handle:
        try:
            catalog.save_catalog_upload(source=handle, filename="not-a-song.txt")
        except ValueError as exc:
            assert "Unsupported audio type" in str(exc)
        else:
            raise AssertionError("unsupported upload should fail")


def test_save_catalog_upload_removes_partial_file_when_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "CATALOG_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(catalog, "MAX_UPLOAD_BYTES", 3)

    try:
        catalog.save_catalog_upload(source=BytesIO(b"audio"), filename="too-large.mp3")
    except ValueError as exc:
        assert "exceeds" in str(exc)
    else:
        raise AssertionError("oversized upload should fail")

    assert list(tmp_path.iterdir()) == []


def test_classify_match_status_thresholds():
    assert catalog.classify_match_status([]) == "no_match"
    assert catalog.classify_match_status([{"confidence": 0.1}]) == "no_match"
    assert catalog.classify_match_status([{"confidence": 0.2}]) == "uncertain_match"
    assert catalog.classify_match_status([{"confidence": 0.54}]) == "uncertain_match"
    assert catalog.classify_match_status([{"confidence": 0.55}]) == "match_found"


def test_catalog_stats_summarizes_index(tmp_path, monkeypatch):
    index_path = tmp_path / "fingerprint_index.pkl"
    payload = {
        "tracks": [
            {"source": "downloaded", "fingerprints": 10},
            {"source": "uploaded", "fingerprints": 4},
        ],
        "track_count": 2,
        "training_track_total": 3,
        "uploaded_track_count": 1,
        "indexed_track_limit": 24,
        "indexed_seconds_per_track": 18,
        "hash_count": 7,
        "embedding_model": "spectral-stat-v1",
        "embedding_count": 2,
        "errors": [],
    }
    import pickle

    with index_path.open("wb") as handle:
        pickle.dump(payload, handle)
    monkeypatch.setattr(catalog, "INDEX_PATH", index_path)

    stats = catalog.catalog_stats()

    assert stats["indexed_tracks"] == 2
    assert stats["downloaded_tracks_indexed"] == 1
    assert stats["uploaded_tracks_indexed"] == 1
    assert stats["track_fingerprints"] == 14
    assert stats["unique_hashes"] == 7
    assert stats["embedding_model"] == "spectral-stat-v1"
    assert stats["embedding_count"] == 2
