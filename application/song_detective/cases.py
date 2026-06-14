from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .config import CASES_PATH, DATA_DIR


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
        "matches": result["matches"],
        "clues": [],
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
    clue_tokens = _tokens(" ".join(str(value) for value in clue_values.values()))
    if not clue_tokens:
        return []

    suggestions = []
    for index, match in enumerate(record.get("matches", [])):
        title_tokens = _tokens(match.get("title", ""))
        artist_tokens = _tokens(match.get("artist", ""))
        display_tokens = _tokens(match.get("display_title", ""))
        filename_tokens = _tokens(match.get("filename", ""))
        overlap = _weighted_overlap(clue_tokens, title_tokens + artist_tokens + display_tokens + filename_tokens)
        fingerprint_score = float(match.get("confidence", 0.0))
        score = min(0.99, overlap * 0.22 + fingerprint_score * 0.78)
        if score > 0:
            suggestions.append(
                {
                    "track_id": match.get("track_id"),
                    "title": match.get("title"),
                    "display_title": match.get("display_title", match.get("title")),
                    "score": round(score, 4),
                    "evidence": _suggestion_evidence(overlap, fingerprint_score),
                    "source": "fingerprint+clues",
                }
            )

    return sorted(suggestions, key=lambda item: item["score"], reverse=True)[:limit]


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


def _tokens(value: str) -> list[str]:
    stop_words = {
        "the",
        "and",
        "with",
        "feat",
        "from",
        "that",
        "this",
        "song",
        "track",
        "music",
    }
    return [
        token
        for token in re.findall(r"[a-z0-9]+", value.lower())
        if len(token) > 2 and token not in stop_words
    ]


def _weighted_overlap(clue_tokens: list[str], candidate_tokens: list[str]) -> float:
    if not clue_tokens or not candidate_tokens:
        return 0.0
    clue_counts = Counter(clue_tokens)
    candidate_counts = Counter(candidate_tokens)
    hits = sum(min(count, candidate_counts[token]) for token, count in clue_counts.items())
    return hits / max(sum(clue_counts.values()), 1)


def _suggestion_evidence(overlap: float, fingerprint_score: float) -> list[str]:
    evidence = [f"Fingerprint candidate confidence contributes {round(fingerprint_score * 100)}%."]
    if overlap:
        evidence.append(f"Text clues overlap with catalog metadata at {round(overlap * 100)}%.")
    else:
        evidence.append("No direct metadata clue overlap; semantic CLAP/MuQ search is the research upgrade.")
    return evidence
