# Song Detective Application

Song Detective is an explainable music-understanding product built around a MERT + MuQ + CLAP ensemble. The Next.js/Carbon interface is the portfolio surface; FastAPI owns inference, catalog indexing, evidence fusion, cases, and analysis.

## Model responsibilities

| Model | Representation | Product role |
| --- | ---: | --- |
| MERT-v1-95M | 768-D | Music-specific acoustic, timbral, rhythmic, and pitch-aware similarity |
| MuQ-large | 1024-D | Robust self-supervised MIR representation and transformation evidence |
| CLAP HTSAT | 512-D | Audio-text retrieval and zero-shot human-readable music profiles |

Vectors are L2-normalized, retained separately for attribution, and concatenated with equal model-block weighting into a 2,304-D late-fusion vector. Fingerprinting supports exact identity verification but does not define the project story.

## Local development

```bash
make setup
make dev
```

- Portfolio UI: `http://127.0.0.1:3000`
- FastAPI docs: `http://127.0.0.1:8000/docs`
- Model registry: `http://127.0.0.1:8000/api/models`

Without the optional ML dependencies, the service reports each missing runtime and uses `spectral-stat-v1` only as a clearly labeled development fallback.

## GPU production profile

Recommended: NVIDIA GPU with 24 GB VRAM, 32 GB RAM, and 20 GB free model/cache storage.

```bash
make gpu-up
```

The container runs CUDA PyTorch, installs `requirements-ml.txt`, activates all three adapters, mounts the local catalog read-only, persists runtime data, and caches model checkpoints in a Docker volume. MuQ runs in fp32 per its official inference guidance.

## Catalog workflow

```bash
make index
```

Each indexed track stores:

- MERT, MuQ, and CLAP vectors
- fused ensemble vector
- CLAP zero-shot profile
- CLAP semantic retrieval vector
- constellation hashes and metadata

Rebuild the index whenever model IDs or `SONG_DETECTIVE_MODEL_STACK` change.

## API surface

- `GET /api/models` — model provenance, state, dimensions, capability, licensing, and hardware profile
- `POST /api/models/analyze` — direct model analysis for an uploaded clip
- `POST /api/catalog/index`
- `POST /api/catalog/tracks`
- `GET /api/catalog/tracks`
- `GET /api/catalog/stats`
- `POST /api/cases`
- `GET /api/cases`
- `GET /api/cases/{case_id}`
- `POST /api/cases/{case_id}/clues`
- `GET /api/cases/{case_id}/producer-lens`

Uploads are extension-checked, streamed, capped at 50 MiB by default, and cleaned up after an oversized partial write.

## Configuration

See `.env.example`. Important model variables:

- `SONG_DETECTIVE_MODEL_STACK=mert,muq,clap`
- `SONG_DETECTIVE_MODEL_DEVICE=auto|cuda|mps|cpu`
- `SONG_DETECTIVE_MERT_MODEL=m-a-p/MERT-v1-95M`
- `SONG_DETECTIVE_MUQ_MODEL=OpenMuQ/MuQ-large-msd-iter`
- `SONG_DETECTIVE_CLAP_MODEL=laion/clap-htsat-unfused`
- `SONG_DETECTIVE_WORKSPACE_ROOT=/path/to/catalog`

## Verification

```bash
make test
```

The local suite verifies adapter selection, fusion math, per-model score attribution, API behavior, persistence, DSP, TypeScript, lint, and frontend production build. Use the CUDA profile for end-to-end checkpoint inference and performance benchmarking.
