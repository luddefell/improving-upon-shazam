from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .catalog import build_catalog_index, list_tracks, match_clip, producer_lens
from .config import APP_ROOT, DATA_DIR, UPLOAD_DIR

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


@app.post("/api/cases")
def create_case(file: UploadFile = File(...)) -> dict:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "clip.mp3").suffix or ".mp3"
    case_id = str(uuid.uuid4())
    destination = UPLOAD_DIR / f"{case_id}{suffix}"
    with destination.open("wb") as handle:
        shutil.copyfileobj(file.file, handle)
    try:
        result = match_clip(destination)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"case_id": case_id, **result}


@app.get("/api/cases/{case_id}")
def get_case(case_id: str) -> dict:
    del case_id
    raise HTTPException(status_code=501, detail="Case persistence is planned for the Spring Boot product API layer.")


@app.post("/api/cases/{case_id}/clues")
def add_clues(case_id: str, clues: dict) -> dict:
    return {
        "case_id": case_id,
        "clues": clues,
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
