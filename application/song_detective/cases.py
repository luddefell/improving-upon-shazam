from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .config import CASES_PATH, DATA_DIR
from .catalog import rank_catalog_by_clues
from .orchestration import orchestration_summary, rank_candidates


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_cases() -> dict[str, dict]:
    if not CASES_PATH.exists():
        return {}
    with CASES_PATH.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data.get("cases", {})


def save_cases(cases: dict[str, dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = CASES_PATH.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump({"cases": cases}, handle, indent=2, sort_keys=True)
    tmp_path.replace(CASES_PATH)


def create_case_record(
    case_id: str,
    upload_path: Path,
    original_filename: str,
    result: dict,
) -> dict:
    cases = load_cases()
    record = {
        "case_id": case_id,
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "original_filename": original_filename,
        "upload_path": str(upload_path.resolve()),
        "status": result["status"],
        "clip_fingerprints": result["clip_fingerprints"],
        "music_understanding": result.get("music_understanding"),
        "model_registry": result.get("model_registry"),
        "matches": result["matches"],
        "clues": [],
        "orchestration": orchestration_summary(matches=result["matches"]),
        "notes": _case_notes(result),
    }
    cases[case_id] = record
    save_cases(cases)
    return record


def get_case_record(case_id: str) -> dict | None:
    return load_cases().get(case_id)


def list_case_records(limit: int = 12) -> list[dict]:
    records = sorted(load_cases().values(), key=lambda item: item["created_at"], reverse=True)
    return [_summarize_case(record) for record in records[:limit]]


def add_case_clues(case_id: str, clues: dict) -> dict | None:
    cases = load_cases()
    record = cases.get(case_id)
    if not record:
        return None
    clue_record = {
        "created_at": utc_now(),
        "values": {
            "memory": str(clues.get("memory", "")).strip(),
            "mood": str(clues.get("mood", "")).strip(),
            "era": str(clues.get("era", "")).strip(),
            "lyrics": str(clues.get("lyrics", "")).strip(),
        },
    }
    record.setdefault("clues", []).append(clue_record)
    record["clue_suggestions"] = score_clue_suggestions(record, clue_record["values"])
    record["orchestration"] = orchestration_summary(clue_record["values"], matches=record.get("matches", []))
    record["updated_at"] = utc_now()
    if record["status"] in {"uncertain_match", "no_match"}:
        record["notes"] = _case_notes(record)
    save_cases(cases)
    return record


def _summarize_case(record: dict) -> dict:
    top_match = record.get("matches", [{}])[0] if record.get("matches") else {}
    return {
        "case_id": record["case_id"],
        "created_at": record["created_at"],
        "status": record["status"],
        "original_filename": record.get("original_filename"),
        "top_match": top_match.get("display_title", top_match.get("title")),
        "top_confidence": top_match.get("confidence"),
        "clue_count": len(record.get("clues", [])),
    }


def score_clue_suggestions(record: dict, clue_values: dict, limit: int = 5) -> list[dict]:
    if not any(str(value).strip() for value in clue_values.values()):
        return []
    suggestions = rank_catalog_by_clues(clue_values, matches=record.get("matches", []), limit=limit)
    if suggestions:
        return suggestions
    return rank_candidates(record.get("matches", []), clue_values=clue_values, limit=limit)


def _case_notes(result: dict) -> list[str]:
    matches = result.get("matches", [])
    if not matches:
        return [
            "No catalog candidate collected enough aligned hashes.",
            "Ask clue questions or index more downloaded songs.",
        ]
    top = matches[0]
    status = result.get("status")
    if status == "match_found":
        return [
            f"Top candidate has {round(top['confidence'] * 100)}% confidence.",
            "Fingerprint evidence is strong enough for the MVP match-found state.",
        ]
    if status == "no_match":
        return [
            f"Top candidate is very weak at {round(top['confidence'] * 100)}%.",
            "Use the detective clues or upload/index the missing reference song.",
        ]
    return [
        f"Top candidate is below confidence threshold at {round(top['confidence'] * 100)}%.",
        "Use clue capture, transformed-audio embeddings, or a larger catalog index next.",
    ]
