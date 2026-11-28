# Song Detective — Portfolio Case Study

## The takeaway

I built a multi-model system that uses machine learning to understand music—not just recognize an audio file.

Song Detective gives three foundation models distinct jobs. MERT extracts music-specific acoustic structure. MuQ adds robust self-supervised representations for music information retrieval. CLAP connects audio to natural language so a listener can search by memory and inspect zero-shot mood, instrumentation, genre, and production signals.

## The problem

Traditional audio fingerprints answer a narrow question: “Is this excerpt from this exact indexed recording?” They are fast and valuable, but they do not explain how two different recordings relate, what a track feels like, or why a natural-language description matches.

I reframed recognition as an evidence problem:

1. What does each music model represent?
2. Where do their similarity judgments agree or disagree?
3. What can the system express in human language?
4. Does exact time-frequency alignment support the learned-model result?

## The model stack

- **MERT-v1-95M:** pools the final four hidden layers into a 768-D music representation.
- **MuQ-large:** mean-pools its last hidden state into a 1024-D fp32 representation learned from Mel-RVQ targets.
- **CLAP HTSAT:** produces 512-D audio and text vectors for retrieval and prompt-relative zero-shot interpretation.

All blocks are normalized and equally weighted before concatenation. The catalog retains both the fused vector and every individual vector, so the interface can show MERT, MuQ, and CLAP scores rather than hiding disagreement behind one number.

## Product design

The model console is the first major section after the hero. It shows checkpoint IDs, runtime state, representation size, role, capability, and license. Candidate cards lead with model similarity, break out each model's score, and label fingerprints as an identity check. A “What the model hears” board translates CLAP prompt comparisons into an interpretable profile while explicitly warning that the scores are relative to the configured prompt set.

The guided fictional case makes that narrative reviewable without redistributing copyrighted audio or requiring multi-gigabyte weights in a browser demo.

## Architecture and deployment

FastAPI lazily loads every checkpoint and exposes a runtime registry. The lightweight environment falls back explicitly; the production profile uses CUDA in a PyTorch container with a persistent Hugging Face cache. The recommended target is a 24 GB NVIDIA GPU, 32 GB system RAM, and 20 GB storage.

The selected MERT and MuQ checkpoints are non-commercial research weights (CC-BY-NC-4.0); CLAP is Apache-2.0. Surfacing those constraints is part of the engineering work, not a footnote.

## What I would measure next

- retrieval Recall@K across clean, noisy, compressed, pitch-shifted, and time-stretched queries
- ablations for MERT-only, MuQ-only, CLAP-only, and ensemble retrieval
- per-model latency, peak VRAM, and index throughput on the target GPU
- zero-shot prompt sensitivity and calibration against a labeled music-tag benchmark
- disagreement analysis to learn when classical identity evidence should override representation similarity

## Portfolio-site copy

> I built a model-first music understanding system using MERT, MuQ, and CLAP. The service preserves each model's embedding and evidence, fuses their representations for retrieval, supports natural-language music search, and explains zero-shot mood, instrumentation, genre, and production signals. A classical fingerprint stage remains as an auditable identity check, while the portfolio interface makes model provenance and disagreement visible.

## Résumé bullets

- Implemented a MERT + MuQ + CLAP inference ensemble producing attributable 768-D, 1024-D, and 512-D music representations with normalized late fusion.
- Built explainable audio-text retrieval and zero-shot music profiling, exposing model provenance, per-model scores, prompt-relative caveats, and runtime state through FastAPI and Next.js.
- Designed a CUDA deployment profile for heavyweight music models and a clearly labeled deterministic development fallback, with tested catalog, upload, case, and evidence workflows.
