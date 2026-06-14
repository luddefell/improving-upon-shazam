# Song Detective MVP

Recruiter-facing MVP for local catalog song recognition. It indexes the MP3s in the parent workspace folder, matches uploaded clips against that catalog, and returns ranked evidence plus a Creator/Producer Lens.

## What This MVP Includes

- FastAPI product/API service with static browser UI.
- Local MP3 training/catalog ingestion from `../*.mp3`.
- Reference-track uploads through `POST /api/catalog/tracks`.
- Shazam-style constellation fingerprint prototype.
- Ranked match results with offset agreement, confidence, and evidence.
- Persistent case history and clue capture backed by local JSON storage.
- Producer Lens with duration, tempo estimate, key estimate, energy curve, and descriptive tags.
- Research notes in [RESEARCH_FINDINGS.md](RESEARCH_FINDINGS.md).
- Reproducible MVP evidence in [MVP_EVALUATION.md](MVP_EVALUATION.md).
- Architecture handoff in [ARCHITECTURE_HANDOFF.md](ARCHITECTURE_HANDOFF.md).

## Quick Start

From this `application` folder:

```bash
python3 scripts/check_environment.py
python3 scripts/index_catalog.py
python3 scripts/make_demo_clip.py
python3 scripts/smoke_mvp.py
python3 scripts/smoke_demo_states.py
python3 scripts/write_evaluation_report.py
python3 -m uvicorn song_detective.api:app --reload --port 8000
```

Then open:

```text
http://127.0.0.1:8000
```

If `python3 scripts/check_environment.py` reports missing FastAPI/Uvicorn even though Anaconda is installed, use the known-good interpreter observed in this workspace:

```bash
/opt/anaconda3/bin/python scripts/check_environment.py
/opt/anaconda3/bin/python scripts/smoke_mvp.py
/opt/anaconda3/bin/python -m uvicorn song_detective.api:app --reload --port 8000
```

## Demo Flow

1. Click **Index Training Songs** or run `python3 scripts/index_catalog.py`.
2. Optionally run `python3 scripts/make_demo_clip.py` to create a short mystery clip from an indexed song.
3. Optionally upload an extra reference track into the catalog.
4. Upload one of the downloaded MP3s, or the generated short clip from `application/data/demo_clips`.
5. Review the ranked case board and evidence.
6. Add clues when confidence is low or when you want to preserve remembered context.
7. Open the Creator/Producer Lens for the top result.

To verify both primary demo states without the browser:

```bash
python3 scripts/smoke_demo_states.py
```

## API Surface

Product-facing MVP endpoints:

- `POST /api/catalog/tracks`
- `GET /api/catalog/tracks`
- `GET /api/catalog/stats`
- `POST /api/cases`
- `GET /api/cases`
- `GET /api/cases/{case_id}`
- `POST /api/cases/{case_id}/clues`
- `GET /api/cases/{case_id}/producer-lens`

Internal ML/audio-service endpoints:

- `POST /internal/index-track`
- `POST /internal/match-clip`
- `GET /internal/analyze-track`

## Notes

By default, indexing uses a recruiter-demo subset of 24 downloaded songs, always includes uploaded reference tracks, and fingerprints 18 seconds per track so first run stays practical. To index every downloaded song:

```bash
python3 scripts/index_catalog.py --full
```

This MVP uses `ffmpeg` to decode MP3 files into temporary WAV files, with a limited `afconvert` fallback for local experimentation.

The classic fingerprint engine is intentionally the baseline. MERT, MuQ, MuQ-MuLan, and CLAP are documented as next-stage embedding layers rather than bundled, because this local MVP currently has no model weights or GPU runtime.
