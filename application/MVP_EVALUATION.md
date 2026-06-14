# Song Detective MVP Evaluation

## Current Catalog Evidence

- MP3 files in workspace: 354
- Training tracks discovered by the indexer: 354
- Tracks indexed for the fast recruiter MVP subset: 24
- Indexed seconds per track: 18
- Unique fingerprint hashes: 157984
- Serialized index size: 10.9 MB

## Known-Track Recognition Smoke Test

- Source catalog file: `Adele - Rolling in the Deep.mp3`
- Generated query clip: `Adele-Rolling-in-the-Deep-clip.mp3`
- Case status: `match_found`
- Clip fingerprints extracted: 32985
- Top candidate: `Adele - Rolling in the Deep`
- Top confidence: 0.99
- Aligned hashes: 4855
- Best offset bins: 237

This supports the MVP claim that the downloaded songs can be used as a custom training/catalog set for exact-recording recognition. It does not prove robustness to pitch shift, time stretch, phone recordings, or heavy filtering.

Status buckets are explicit in the MVP: `match_found` for high-confidence candidates, `uncertain_match` for weak-but-present candidates, and `no_match` when the evidence is too weak or absent.

## Creator/Producer Lens Smoke Test

- Lens track: `Adele - Rolling in the Deep`
- BPM estimate: 104
- Key estimate: G
- Mood tags: mid-tempo, warm, high-energy
- Genre tags: mainstream pop/rock candidate

These features are intentionally heuristic. They make the demo useful today while marking MERT/MuQ-style representations as the research-grade upgrade path for richer MIR tasks.

## Detective Clue Smoke Test

- Top clue suggestion: `Adele - Rolling in the Deep`
- Clue score: 0.8979
- Suggestion source: `fingerprint+clues`

The clue path currently fuses metadata-token overlap with fingerprint confidence. This is a product bridge, not a final research claim. The planned research upgrade is CLAP or MuQ-MuLan style audio-text retrieval over the catalog.

## Research Interpretation

The MVP follows Avery Wang's fingerprinting pattern for fast, explainable exact matches. The separate neural-audio papers change the roadmap rather than the current claim: use MERT/MuQ embeddings for transformed-audio robustness and music understanding, then use CLAP/MuQ-MuLan for clue-based semantic retrieval.
