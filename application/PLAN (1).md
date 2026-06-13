# Song Detective Recruiter MVP Plan

## Summary
Build a polished recruiter-facing MVP for **Song Detective**: a web app that accepts an audio clip, runs a detective-style recognition workflow against a user-uploaded catalog, shows ranked candidate matches with evidence, and generates a **Creator/Producer Lens** after identification.

Architecture will be a **modular full-stack app**, not full microservices: **Next.js + IBM Carbon frontend**, **Spring Boot product API**, and a **Python FastAPI ML/audio service** for audio analysis.

## Key Changes

### Frontend: Next.js + IBM Carbon
- Create a Carbon-based app with three main views:
  - **Detect**: upload/record audio clip, submit for analysis, view job progress.
  - **Case Results**: ranked candidate board with confidence, evidence, waveform preview, and fallback clue prompts.
  - **Creator/Producer Lens**: BPM, key, mood, energy curve, genre tags, and production notes.
- Use TypeScript, Carbon React components, Carbon icons, and a technical “music investigation console” visual style.
- Include recruiter-friendly demo states: empty state, processing state, match found, uncertain match, and no-match detective quiz.

### Backend: Spring Boot Product API
- Spring Boot owns the product workflow:
  - create detection cases
  - accept uploaded query clips
  - accept uploaded catalog tracks
  - call Python ML service
  - merge/rank results
  - store case history and metadata
  - expose clean REST endpoints for the frontend
- Minimum REST surface:
  - `POST /api/catalog/tracks` upload a reference song into the catalog
  - `GET /api/catalog/tracks` list indexed songs
  - `POST /api/cases` create a detection case from an uploaded clip
  - `GET /api/cases/{id}` fetch case status/results
  - `POST /api/cases/{id}/clues` add detective quiz clues when confidence is low
  - `GET /api/cases/{id}/producer-lens` fetch analysis after identification

### Python ML Audio Service
- Python FastAPI service owns audio intelligence:
  - normalize audio with `ffmpeg`
  - extract baseline audio features with `librosa` / `Essentia`
  - implement a first-pass Shazam-style fingerprint prototype for the uploaded catalog
  - return candidate matches with evidence signals
  - generate Creator/Producer Lens data: BPM, key estimate, energy profile, mood/genre tags where feasible
- Keep ML service internal-facing for v1:
  - `POST /internal/index-track`
  - `POST /internal/match-clip`
  - `POST /internal/analyze-track`

### Data + Storage
- Use PostgreSQL for app data:
  - catalog tracks
  - detection cases
  - candidate matches
  - clue responses
  - producer lens summaries
- Store uploaded audio locally for the MVP, behind a storage abstraction so it can later move to S3/R2.
- Use pgvector only if the MVP reaches embedding search; otherwise leave a clear extension point for MERT/MuQ/CLAP embeddings.

## MVP Flow
1. User uploads catalog tracks.
2. Backend sends each track to Python service for indexing and feature extraction.
3. User uploads or records a mystery clip.
4. Spring Boot creates a detection case.
5. Python service attempts custom catalog matching.
6. Spring Boot ranks candidates and returns a detective-style evidence board.
7. If confidence is low, frontend asks structured clue questions.
8. After a selected/confirmed match, the app shows Creator/Producer Lens.
9. Recruiter demo highlights: custom engine, clean architecture, ML service boundary, and polished Carbon UI.

## Test Plan
- Frontend:
  - upload flow renders correctly
  - processing/results/error states work
  - candidate board and producer lens render from mocked and real API responses
- Spring Boot:
  - catalog upload creates track records
  - case creation stores audio metadata and returns status
  - case result endpoint returns ranked candidates
  - clue endpoint updates a case
- Python service:
  - accepts audio uploads
  - extracts duration/basic features
  - indexes a small catalog
  - returns a plausible ranked match for a known clip
- End-to-end demo:
  - upload 3-5 catalog songs
  - submit a clip from one catalog song
  - see ranked result and Creator/Producer Lens
  - show no-match or low-confidence path with clue quiz

## Assumptions
- First goal prioritizes **recruiter MVP polish** over research-grade recognition accuracy.
- User will provide/upload the demo catalog.
- No full microservices for v1; use one Spring Boot app plus one Python ML service.
- External recognition APIs like AudD/ACRCloud are not required for the first MVP, but the architecture should leave room for them.
- Spotify integration is deferred unless needed for metadata links after the core demo works.


Frontend: Next.js + TypeScript + IBM Carbon
Main backend: Java Spring Boot
ML service: Python FastAPI
Database: PostgreSQL
Vector search: pgvector first, Qdrant later if needed
Queue: Redis + background workers
Storage: S3-compatible storage, maybe local MinIO for demo
External APIs: AudD/ACRCloud fallback, Spotify metadata
Deployment: Docker Compose for local, cloud-ready containers

Next.js + IBM Carbon frontend
  |
  | REST/JSON
  v
Spring Boot API
  |
  |-- Auth / users
  |-- Song detection cases
  |-- Spotify integration
  |-- Candidate ranking orchestration
  |-- Creator/Producer Lens results
  |-- Postgres
  |-- Object storage for audio clips
  |
  | async job / internal HTTP
  v
Python ML Audio Service
  |
  |-- audio normalization
  |-- classic Shazam-style fingerprinting
  |-- MERT/MuQ/CLAP embeddings
  |-- BPM/key/mood/genre analysis
  |-- vector search via Qdrant or pgvector
  |
  v
External APIs fallback
  AudD / ACRCloud / Spotify / MusicBrainz

  Frontend: Next.js
Backend API: FastAPI
Worker queue: Celery + Redis, RQ, or Temporal
Audio processing: ffmpeg, librosa, Essentia
Classic fingerprint: custom Shazam-style peak hashing
Neural embeddings: MERT or MuQ
Vector search: Qdrant or pgvector
Text/audio clue search: CLAP or MuQ-MuLan
Fallback recognition: AudD/ACRCloud
Metadata: Spotify, MusicBrainz, YouTube/Apple links

Yes. We can narrow this into a real concept:
Song Detective is not “ask AI what song this is.” It is a hybrid audio search engine that tries exact recognition first, then moves into clue-based investigation, then turns the answer into a Creator/Producer Lens.
Key Papers / Models
Avery Wang, “An Industrial-Strength Audio Search Algorithm”
This is the classic Shazam-style idea. It turns audio into a spectrogram, finds strong frequency peaks, pairs peaks into hashes, then searches a huge hash table. It is fast, robust to noise, and great when the exact recording is in the database.
Our takeaway: build this as the baseline engine.
Robust Neural Audio Fingerprinting using Music Foundation Models
This is the newer direction. It argues that TikTok-style music is often sped up, pitch-shifted, compressed, filtered, or distorted, so classic fingerprints can struggle. The paper uses music foundation models like MERT and MuQ as fingerprint backbones, plus heavy audio augmentations.
Our takeaway: our engine’s twist could be “recognizes transformed versions better.”
MERT: Acoustic Music Understanding Model
MERT is a self-supervised music model trained to understand musical audio, including pitched and tonal information. It is useful for music understanding tasks like genre, mood, instruments, key-ish features, and similarity.
Our takeaway: use MERT for “what does this sound like?” not just “what exact file is this?”
MuQ: Self-Supervised Music Representation Learning
MuQ is another music representation model. The paper says MuQ and MuQ-MuLan are useful for tagging and music-text embedding. This matters because we want both audio search and text clue search.
Our takeaway: use MuQ/MuLan-style embeddings for “sad 2000s piano pop, female vocal” searches.
CLAP: Learning Audio Concepts From Natural Language Supervision
CLAP maps audio and text into the same embedding space. That means audio can be searched with language, and language clues can be matched against audio-like descriptions.