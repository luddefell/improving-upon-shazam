from io import BytesIO

from fastapi import UploadFile

from song_detective import api
from song_detective.api import app


def test_plan_rest_surface_is_registered():
    routes = {
        (route.path, method)
        for route in app.routes
        if hasattr(route, "methods")
        for method in route.methods
    }

    expected = {
        ("/api/catalog/tracks", "GET"),
        ("/api/catalog/tracks", "POST"),
        ("/api/catalog/stats", "GET"),
        ("/api/cases", "GET"),
        ("/api/cases", "POST"),
        ("/api/cases/{case_id}", "GET"),
        ("/api/cases/{case_id}/clues", "POST"),
        ("/api/cases/{case_id}/producer-lens", "GET"),
        ("/internal/index-track", "POST"),
        ("/internal/match-clip", "POST"),
        ("/internal/analyze-track", "GET"),
        ("/internal/analyze-track", "POST"),
    }

    assert expected.issubset(routes)


def test_carbon_dev_origin_is_allowed():
    middleware = next(item for item in app.user_middleware if item.cls.__name__ == "CORSMiddleware")

    assert "http://127.0.0.1:3000" in middleware.options["allow_origins"]


def test_case_upload_rejects_non_audio_files(tmp_path):
    upload = UploadFile(filename="notes.txt", file=BytesIO(b"not audio"))

    try:
        api._save_upload(upload, tmp_path, "case")
    except ValueError as exc:
        assert "Unsupported audio type" in str(exc)
    else:
        raise AssertionError("non-audio upload should fail")


def test_case_upload_removes_partial_file_when_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "MAX_UPLOAD_BYTES", 3)
    upload = UploadFile(filename="clip.flac", file=BytesIO(b"audio"))

    try:
        api._save_upload(upload, tmp_path, "case")
    except ValueError as exc:
        assert "exceeds" in str(exc)
    else:
        raise AssertionError("oversized upload should fail")

    assert list(tmp_path.iterdir()) == []
