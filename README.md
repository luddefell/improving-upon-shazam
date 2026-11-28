# Song Detective

**Machine learning for music understanding.**

Song Detective is a model-first music intelligence system. It combines three pretrained foundation models to understand how music sounds, what it resembles, and how listeners describe it:

- **MERT-v1-95M** for music-specific acoustic, tonal, timbral, and rhythmic representations
- **MuQ-large** for robust self-supervised music features learned with Mel-RVQ targets
- **CLAP** for joint audio-language retrieval and zero-shot mood, instrumentation, genre, and production probes

Each model produces an attributable score. A normalized late-fusion representation drives similarity, while constellation fingerprinting remains a supporting exact-recording identity check.

## Product highlights

- Real MERT, MuQ, and CLAP inference adapters with lazy checkpoint loading
- Separate per-model vectors plus a 2,304-dimensional fused representation
- Natural-language-to-music retrieval in CLAP's shared embedding space
- Explainable zero-shot music profiles with explicit prompt-relative score disclaimers
- Model-first rank fusion with visible MERT, MuQ, CLAP, fingerprint, and clue evidence
- Responsive Next.js/IBM Carbon model console and recruiter-safe guided case
- FastAPI endpoints for model status, direct model analysis, indexing, matching, cases, and Producer Lens
- CUDA deployment profile for the complete ensemble

## Run the interface locally

Requirements: Python 3.11+, Node.js 20+, npm, and ffmpeg.

```bash
make setup
make dev
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000). The interface and guided case run with an explicit deterministic development fallback when model weights are unavailable.

## Run the full model stack

The full ensemble is designed for an NVIDIA GPU with 24 GB VRAM, 32 GB system RAM, and roughly 20 GB of model/cache storage.

```bash
make gpu-up
```

This starts the FastAPI model service from `docker-compose.gpu.yml`, enables `mert,muq,clap`, and persists downloaded checkpoints in a Docker volume. Then run the frontend with `make frontend`.

For a non-container GPU environment:

```bash
make setup
make setup-ml
make dev
```

## Build the model index

Place audio you own or have permission to use in the repository root, then run:

```bash
make index
```

The index stores every model vector separately, the fused vector, CLAP semantic profile, and fingerprint evidence. Reindex whenever the configured model stack changes.

## System shape

```text
audio ─┬─> MERT 768-D ─┐
       ├─> MuQ 1024-D ─┼─> normalized late fusion ─> model-first ranking
       ├─> CLAP 512-D ─┘              │
text ──┴──────────────> CLAP retrieval│
fingerprint ──────────────────────────┴─> supporting identity evidence
```

## Verification

```bash
make test
```

The local release gate covers adapter contracts, fusion math, attributable scores, API behavior, DSP, persistence, TypeScript, lint, and the production frontend build. Full checkpoint inference requires the GPU profile.

## Documentation

- [Portfolio case study](application/PORTFOLIO_CASE_STUDY.md)
- [Detailed application guide](application/README.md)
- [Architecture handoff](application/ARCHITECTURE_HANDOFF.md)
- [Submission checklist](application/SUBMISSION_CHECKLIST.md)

## Scope and licensing

Exact recording recognition is limited to the indexed user-owned catalog. The model cards and licenses remain authoritative: CLAP is Apache-2.0; the selected MERT and MuQ weights are CC-BY-NC-4.0, so this configuration is suitable for research and portfolio demonstration, not an unreviewed commercial deployment. Local audio and generated indexes are ignored by Git.
