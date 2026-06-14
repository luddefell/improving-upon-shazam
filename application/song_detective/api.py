from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .catalog import build_catalog_index, catalog_stats, list_tracks, match_clip, producer_lens, save_catalog_upload
from .cases import add_case_clues, create_case_record, get_case_record, list_case_records
from .config import APP_ROOT, DATA_DIR, INTERNAL_UPLOAD_DIR, UPLOAD_DIR

app = FastAPI(title="Song Detective MVP", version="0.1.0")

static_dir = APP_ROOT / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
def home() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.post("/api/catalog/index")
def index_catalog(full: bool = False) -> dict:
    catalog = build_catalog_index(max_tracks=None if full else 24)
    return {
        "track_count": catalog["track_count"],
        "training_track_total": catalog.get("training_track_total", catalog["track_count"]),
        "hash_count": catalog["hash_count"],
        "errors": catalog.get("errors", []),
        "message": "Training catalog indexed from downloaded songs.",
    }


@app.get("/api/catalog/tracks")
def get_tracks() -> dict:
    tracks = list_tracks()
    return {"tracks": tracks, "count": len(tracks)}


@app.get("/api/catalog/stats")
def get_catalog_stats() -> dict:
    return catalog_stats()


@app.post("/api/catalog/tracks")
def upload_track(file: UploadFile = File(...)) -> dict:
    try:
        saved = save_catalog_upload(file.file, file.filename)
        catalog = build_catalog_index(max_tracks=24)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not index uploaded track: {exc}") from exc
    return {
        "track": saved,
        "catalog": {
            "track_count": catalog["track_count"],
            "training_track_total": catalog.get("training_track_total", catalog["track_count"]),
            "hash_count": catalog["hash_count"],
        },
        "message": "Reference track uploaded and catalog index refreshed.",
    }


@app.post("/api/cases")
def create_case(file: UploadFile = File(...)) -> dict:
    case_id = str(uuid.uuid4())
    destination = _save_upload(file, UPLOAD_DIR, case_id)
    try:
        result = match_clip(destination)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    record = create_case_record(
        case_id=case_id,
        upload_path=destination,
        original_filename=file.filename or destination.name,
        result=result,
    )
    return record


@app.post("/internal/index-track")
def internal_index_track(file: UploadFile = File(...)) -> dict:
    return upload_track(file)


@app.post("/internal/match-clip")
def internal_match_clip(file: UploadFile = File(...)) -> dict:
    clip_id = str(uuid.uuid4())
    destination = _save_upload(file, INTERNAL_UPLOAD_DIR, clip_id)
    try:
        return match_clip(destination)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/internal/analyze-track")
def internal_analyze_track(track_id: str) -> dict:
    try:
        return producer_lens(track_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Track not found") from exc


@app.get("/api/cases")
def list_cases(limit: int = 12) -> dict:
    cases = list_case_records(limit=limit)
    return {"cases": cases, "count": len(cases)}


@app.get("/api/cases/{case_id}")
def get_case(case_id: str) -> dict:
    record = get_case_record(case_id)
    if not record:
        raise HTTPException(status_code=404, detail="Case not found")
    return record


@app.post("/api/cases/{case_id}/clues")
def add_clues(case_id: str, clues: dict) -> dict:
    record = add_case_clues(case_id, clues)
    if not record:
        raise HTTPException(status_code=404, detail="Case not found")
    return {
        **record,
        "message": "Clues captured. Embedding-based clue ranking is the next research layer.",
    }


@app.get("/api/cases/{case_id}/producer-lens")
def get_lens(case_id: str, track_id: str) -> dict:
    del case_id
    try:
        return producer_lens(track_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Track not found") from exc


@app.get("/api/health")
def health() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return {"ok": True}


def _save_upload(file: UploadFile, directory: Path, stem: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "clip.mp3").suffix or ".mp3"
    destination = directory / f"{stem}{suffix}"
    with destination.open("wb") as handle:
        shutil.copyfileobj(file.file, handle)
    return destination
