# Song Detective Architecture Handoff

## Current MVP Shape

The current implementation is a FastAPI-first recruiter MVP. It keeps the product API, static UI, and internal audio intelligence in one Python app so the core workflow can be demonstrated locally without standing up Spring Boot, Next.js, PostgreSQL, Redis, or object storage.

This is a deliberate MVP compression of the original plan:

- The product-facing REST surface exists under `/api`.
- The internal audio-service surface exists under `/internal`.
- The static browser UI is served from FastAPI.
- Local JSON and pickle files stand in for PostgreSQL and search/index storage.
- Local folders stand in for object storage.

## Implemented From The Plan

### Detect Workflow

- Upload a mystery clip through `POST /api/cases`.
- Decode audio with `ffmpeg`.
- Match against the indexed local catalog.
- Return ranked candidates with confidence and evidence.
- Persist case history in `application/data/cases.json`.

### Catalog Workflow

- Index downloaded MP3 files from the workspace root.
- Upload reference tracks through `POST /api/catalog/tracks`.
- Always include uploaded reference tracks in the index.
- Expose indexed catalog rows through `GET /api/catalog/tracks`.
- Expose catalog/index evidence through `GET /api/catalog/stats`.

### ML / Audio Service Boundary

- `POST /internal/index-track`
- `POST /internal/match-clip`
- `GET /internal/analyze-track`

These currently call the same local Python functions as the product API. They are intentionally shaped so a future Spring Boot product API can call this Python service over HTTP without changing the audio core.

### Creator/Producer Lens

- BPM estimate.
- Key estimate.
- Energy curve.
- Mood tags.
- Genre hints.
- Production notes.

The current lens is heuristic signal processing. The research path is to enrich or replace these features with MERT/MuQ embeddings.

### Detective Clues

- Persist structured clue answers.
- Generate clue suggestions by fusing metadata-token overlap with fingerprint confidence.
- Show clue suggestions in the UI.

This is a product bridge. The research-grade version should use CLAP or MuQ-MuLan style audio-text embeddings.

## Deliberately Deferred

### Next.js + IBM Carbon

The current UI is static HTML/CSS/JS. A Next.js + Carbon rewrite should happen after the interaction model stabilizes. The existing UI already defines the needed screens and API contracts.

### Spring Boot Product API

The current FastAPI app owns both product orchestration and audio intelligence. A Spring Boot layer can be added later by moving product workflows to Java and calling the existing `/internal` endpoints.

### PostgreSQL / pgvector

Current persistence is:

- `cases.json` for cases and clues.
- `fingerprint_index.pkl` for the audio hash index.
- local folders for uploaded audio.

PostgreSQL should replace JSON case storage when multi-user history, migrations, auth, and richer case querying matter. pgvector should wait until neural embeddings are introduced.

### Redis / Workers

Indexing and matching are synchronous for MVP simplicity. Background jobs become useful when full-catalog indexing, batch augmentation, or embedding extraction is added.

### Neural Embeddings

MERT, MuQ, MuQ-MuLan, and CLAP are incorporated into the research roadmap, not bundled as local model inference. The MVP intentionally proves the exact-match baseline first.

## Current Evidence

See `MVP_EVALUATION.md` for the generated local snapshot. Current proof points include:

- 354 MP3 files discovered in the workspace.
- 24 downloaded tracks indexed for the fast demo subset.
- 157,984 unique fingerprint hashes.
- Known-track recognition of `Adele - Rolling in the Deep` at 0.99 confidence.
- Demo-state smoke coverage for `match_found` and `no_match`.
- Producer Lens smoke output for BPM/key.
- Clue suggestion smoke output for metadata-assisted investigation.

## Recommended Next Steps

1. Add a small frontend test harness around the static UI states, or migrate the UI to Next.js + Carbon if visual polish is now the priority.
2. Replace JSON case storage with SQLite or PostgreSQL, keeping the current case schema.
3. Add an augmentation script for pitch shift, time stretch, compression, and filtering to create the first transformed-audio evaluation set.
4. Add an embedding placeholder table or file format, then experiment with CLAP/MuQ-MuLan clue search offline.
5. Split the FastAPI app into `product_api` and `ml_service` packages only when the Spring Boot boundary is ready to be implemented.
