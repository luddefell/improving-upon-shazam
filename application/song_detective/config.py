from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = APP_ROOT.parent
DATA_DIR = APP_ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
INTERNAL_UPLOAD_DIR = DATA_DIR / "internal_uploads"
CATALOG_UPLOAD_DIR = DATA_DIR / "catalog_uploads"
INDEX_PATH = DATA_DIR / "fingerprint_index.pkl"
CASES_PATH = DATA_DIR / "cases.json"

SUPPORTED_AUDIO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac", ".aiff", ".aif"}
