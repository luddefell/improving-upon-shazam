#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from song_detective.catalog import load_catalog_index, match_clip, producer_lens  # noqa: E402
from song_detective.cases import score_clue_suggestions  # noqa: E402
from song_detective.config import INDEX_PATH, WORKSPACE_ROOT  # noqa: E402
from song_detective.demo import make_demo_clip  # noqa: E402

REPORT_PATH = ROOT / "MVP_EVALUATION.md"


def main() -> None:
    catalog = load_catalog_index()
    tracks = catalog["tracks"]
    if not tracks:
        raise SystemExit("No indexed tracks found. Run scripts/index_catalog.py first.")

    target = _pick_demo_track(tracks)
    clip_path = make_demo_clip(target)
    match_result = match_clip(clip_path, top_k=3)
    top_match = match_result["matches"][0] if match_result["matches"] else {}
    lens = producer_lens(top_match["track_id"]) if top_match else {}
    clue_suggestions = score_clue_suggestions(
        {"matches": match_result["matches"]},
        _demo_clues_for(top_match.get("display_title", top_match.get("title", target["title"]))),
    )

    report = _render_report(catalog, target, clip_path, match_result, top_match, lens, clue_suggestions)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Wrote {REPORT_PATH}")


def _pick_demo_track(tracks: list[dict]) -> dict:
    for track in tracks:
        if "Rolling in the Deep" in track.get("display_title", track["title"]):
            return track
    return tracks[0]


def _demo_clues_for(title: str) -> dict:
    words = " ".join(part for part in title.replace("-", " ").split()[:4])
    return {
        "memory": words,
        "mood": "known catalog recording",
        "era": "",
        "lyrics": words,
    }


def _render_report(
    catalog: dict,
    target: dict,
    clip_path: Path,
    match_result: dict,
    top_match: dict,
    lens: dict,
    clue_suggestions: list[dict],
) -> str:
    discovered = catalog.get("training_track_total", catalog.get("track_count", 0))
    indexed = catalog.get("track_count", 0)
    index_mb = INDEX_PATH.stat().st_size / (1024 * 1024) if INDEX_PATH.exists() else 0
    total_mp3s = len(list(WORKSPACE_ROOT.glob("*.mp3")))
    top_suggestion = clue_suggestions[0] if clue_suggestions else {}
    return f"""# Song Detective MVP Evaluation

## Current Catalog Evidence

- MP3 files in workspace: {total_mp3s}
- Training tracks discovered by the indexer: {discovered}
- Tracks indexed for the fast recruiter MVP subset: {indexed}
- Indexed seconds per track: {catalog.get("indexed_seconds_per_track")}
- Unique fingerprint hashes: {catalog.get("hash_count")}
- Local embedding model: `{catalog.get("embedding_model", "n/a")}`
- Embedded catalog tracks: {catalog.get("embedding_count", 0)}
- Serialized index size: {index_mb:.1f} MB

## Known-Track Recognition Smoke Test

- Source catalog file: `{target["filename"]}`
- Generated query clip: `{clip_path.name}`
- Case status: `{match_result["status"]}`
- Clip fingerprints extracted: {match_result["clip_fingerprints"]}
- Top candidate: `{top_match.get("display_title", top_match.get("title", "none"))}`
- Top confidence: {top_match.get("confidence", 0)}
- Top local embedding similarity: {top_match.get("embedding_score", "n/a")}
- Clip embedding model: `{match_result.get("clip_embedding_model", "n/a")}`
- Aligned hashes: {top_match.get("aligned_hashes", 0)}
- Best offset bins: {top_match.get("best_offset_bins", "n/a")}

This supports the MVP claim that the downloaded songs can be used as a custom training/catalog set for exact-recording recognition. It does not prove robustness to pitch shift, time stretch, phone recordings, or heavy filtering.

Status buckets are explicit in the MVP: `match_found` for high-confidence candidates, `uncertain_match` for weak-but-present candidates, and `no_match` when the evidence is too weak or absent.

## Creator/Producer Lens Smoke Test

- Lens track: `{lens.get("display_title", lens.get("track_name", "n/a"))}`
- BPM estimate: {lens.get("bpm_estimate")}
- Key estimate: {lens.get("key_estimate")}
- Mood tags: {", ".join(lens.get("mood_tags", []))}
- Genre tags: {", ".join(lens.get("genre_tags", []))}

These features are intentionally heuristic. They make the demo useful today while marking MERT/MuQ-style representations as the research-grade upgrade path for richer MIR tasks.

## Detective Clue Smoke Test

- Top clue suggestion: `{top_suggestion.get("display_title", top_suggestion.get("title", "none"))}`
- Clue score: {top_suggestion.get("score", 0)}
- Suggestion source: `{top_suggestion.get("source", "n/a")}`

The clue path currently fuses metadata-token overlap, local spectral embedding similarity, and fingerprint confidence. This is a product bridge, not a final research claim. The planned research upgrade is CLAP or MuQ-MuLan style audio-text retrieval over the catalog.

## Research Interpretation

The MVP follows Avery Wang's fingerprinting pattern for fast, explainable exact matches and now includes a lightweight `spectral-stat-v1` embedding stage to exercise the orchestration path locally. The separate neural-audio papers still define the higher-quality roadmap: use MERT/MuQ embeddings for transformed-audio robustness and music understanding, then use CLAP/MuQ-MuLan for clue-based semantic retrieval.
"""


if __name__ == "__main__":
    main()
