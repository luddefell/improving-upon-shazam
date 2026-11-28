import os
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = Path(os.getenv("SONG_DETECTIVE_WORKSPACE_ROOT", str(APP_ROOT.parent))).resolve()
DATA_DIR = APP_ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
INTERNAL_UPLOAD_DIR = DATA_DIR / "internal_uploads"
CATALOG_UPLOAD_DIR = DATA_DIR / "catalog_uploads"
INDEX_PATH = DATA_DIR / "fingerprint_index.pkl"
CASES_PATH = DATA_DIR / "cases.json"

SUPPORTED_AUDIO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac", ".aiff", ".aif", ".flac"}
MAX_UPLOAD_BYTES = int(os.getenv("SONG_DETECTIVE_MAX_UPLOAD_BYTES", str(50 * 1024 * 1024)))

DEFAULT_CORS_ORIGINS = "http://127.0.0.1:3000,http://localhost:3000"
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("SONG_DETECTIVE_CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]
