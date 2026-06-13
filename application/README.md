# Song Detective MVP

Recruiter-facing MVP for local catalog song recognition. It indexes the MP3s in the parent workspace folder, matches uploaded clips against that catalog, and returns ranked evidence plus a Creator/Producer Lens.

## What This MVP Includes

- FastAPI product/API service with static browser UI.
- Local MP3 training/catalog ingestion from `../*.mp3`.
- Shazam-style constellation fingerprint prototype.
- Ranked match results with offset agreement, confidence, and evidence.
- Producer Lens with duration, tempo estimate, key estimate, energy curve, and descriptive tags.
- Research notes in [RESEARCH_FINDINGS.md](RESEARCH_FINDINGS.md).

## Quick Start

From this `application` folder:

```bash
python3 scripts/index_catalog.py
python3 -m uvicorn song_detective.api:app --reload --port 8000
```

Then open:

```text
http://127.0.0.1:8000
```

## Demo Flow

1. Click **Index Training Songs** or run `python3 scripts/index_catalog.py`.
2. Upload one of the downloaded MP3s, or a short clip cut from one of them.
3. Review the ranked case board and evidence.
4. Open the Creator/Producer Lens for the top result.

## Notes

By default, indexing uses a recruiter-demo subset of 24 downloaded songs and 18 seconds per track so first run stays practical. To index every downloaded song:

```bash
python3 scripts/index_catalog.py --full
```

This MVP uses `ffmpeg` to decode MP3 files into temporary WAV files, with a limited `afconvert` fallback for local experimentation.

The classic fingerprint engine is intentionally the baseline. MERT, MuQ, MuQ-MuLan, and CLAP are documented as next-stage embedding layers rather than bundled, because this local MVP currently has no model weights or GPU runtime.
