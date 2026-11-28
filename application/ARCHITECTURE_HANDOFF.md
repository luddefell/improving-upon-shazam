# Architecture Handoff

## Product boundary

`frontend-carbon` is the primary Next.js/TypeScript interface. `song_detective` is the FastAPI inference and product service. The browser uses the same-origin Next.js proxy; no checkpoint logic lives in React.

## Model pipeline

```text
decoded mono audio
   ├─ 24 kHz ─> MERT-v1-95M ─> final-4-layer mean pool ─> 768-D
   ├─ 24 kHz ─> MuQ-large ────> last-state mean pool ────> 1024-D
   └─ 48 kHz ─> CLAP HTSAT ───> audio projection ─────────> 512-D
                                      │
natural language ─> CLAP text projection ─> retrieval + zero-shot probes

L2-normalized model blocks ─> equal block weighting ─> 2304-D fused vector
constellation hashes ────────────────────────────────> identity evidence
```

The model implementation is in `song_detective/music_models.py`. Each runtime:

- checks optional dependencies without importing heavyweight frameworks at startup;
- loads its official checkpoint lazily;
- selects CUDA, MPS, or CPU from `SONG_DETECTIVE_MODEL_DEVICE`;
- resamples to the checkpoint's required rate;
- catches load errors and exposes them through the registry;
- returns an L2-normalized Python vector for persistence.

MuQ stays fp32 because its official repository warns that lower-precision inference can produce NaNs.

## Index schema

Every track stores:

- `model_embeddings.mert`
- `model_embeddings.muq`
- `model_embeddings.clap`
- `embedding` — fused representation
- `semantic_embedding` — CLAP audio vector for text retrieval
- `music_understanding` — prompt-relative CLAP profile
- fingerprint hashes, metadata, and file provenance

The index also stores the active model identity and adapter states. `catalog_stats()` reports `needs_model_reindex` when the persisted and configured stacks differ.

## Query and ranking

Queries run the same three encoders. `model_similarity_scores()` preserves model attribution, while fused cosine similarity drives the main representation score. Model-first weights are used when the checkpoint identity contains MERT, MuQ, or CLAP; the fallback policy increases fingerprint weight when only deterministic vectors are available.

CLAP embeds clue text directly. It is compared against catalog CLAP audio vectors, allowing memory descriptions to retrieve tracks beyond exact fingerprint candidates.

## Zero-shot interpretation

CLAP compares the query audio vector against grouped prompt banks for mood, instrumentation, genre, and production character. A temperature-scaled softmax ranks labels inside each group. These are relative prompt-set scores—not calibrated classification probabilities—and the API/UI state that limitation.

## API contracts

- `GET /api/models` returns checkpoints, state, dimensions, roles, capabilities, licenses, papers, ensemble composition, and hardware profile.
- `POST /api/models/analyze` returns direct model analysis for an uploaded clip.
- Catalog and case endpoints include model provenance and per-model evidence.
- Internal endpoints remain available for service extraction if the product API is later split from GPU inference workers.

## Deployment

The full stack uses `Dockerfile.ml` and `docker-compose.gpu.yml`:

- PyTorch CUDA 12.4 runtime
- NVIDIA GPU reservation
- all three adapters enabled
- persistent Hugging Face cache volume
- runtime data volume
- read-only catalog workspace mount

Recommended capacity: 24 GB NVIDIA VRAM, 32 GB RAM, and 20 GB model/cache storage. For horizontal scale, split indexing and interactive inference into separate GPU workers and move the pickle/JSON stores to object storage plus Postgres.

## Verification boundary

Local tests cover fusion math, adapter registry, per-model attribution, API/product behavior, DSP, uploads, persistence, and frontend builds without downloading checkpoints. GPU CI should add a small licensed fixture set and assert:

- correct output dimensions;
- finite normalized embeddings;
- stable inference across repeated runs;
- query/index model identity match;
- latency and peak VRAM budgets;
- end-to-end retrieval over transformed clips.

## Licensing

CLAP is Apache-2.0. The selected MERT and MuQ weights are CC-BY-NC-4.0. Any commercial deployment must replace or separately license non-commercial checkpoints.
