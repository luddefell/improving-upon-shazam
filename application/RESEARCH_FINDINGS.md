# Song Detective Research Findings

## MVP Research Position

Song Detective should start with a classic audio fingerprint engine, then add neural embeddings where the classic engine is weakest. The MVP therefore implements a Shazam-style constellation hash index over the downloaded songs, while leaving explicit seams for MERT/MuQ/CLAP-style embedding search.

## Papers Incorporated

### Avery Wang, "An Industrial-Strength Audio Search Algorithm"

Wang's Shazam paper is the correct MVP baseline: convert audio into a time-frequency representation, find stable spectrogram peaks, pair peaks into compact hashes, and vote by consistent time offsets. This matters because exact-recording recognition needs speed and explainability more than a large model.

Implementation translation:

- `song_detective.fingerprint.extract_fingerprints` finds prominent peaks in a spectrogram.
- Nearby peak pairs become hashes with anchor times.
- Matching counts hash collisions that agree on the same time offset.
- The UI exposes this as "aligned hashes" and "offset agreement" evidence.

### Robust Neural Audio Fingerprinting Using Music Foundation Models

This newer neural-fingerprinting direction argues that modern short-form music usage often changes pitch, speed, compression, filtering, or room response. Classic fingerprints can fail when the signal is transformed enough that exact spectral peak pairs move.

Implementation translation:

- MVP does not claim transformed-audio robustness yet.
- The data model and API keep a place for `embedding_score`.
- The next research sprint should train/evaluate on augmented versions of the downloaded catalog: time stretch, pitch shift, compression, filtering, and room/mic simulation.

### MERT: Acoustic Music Understanding Model

MERT is useful for music understanding rather than only exact lookup. Its strength is representing tonal and pitched music information across downstream MIR tasks.

Implementation translation:

- Producer Lens is treated as a first-class output, not a decorative summary.
- The MVP estimates tempo, key, brightness, energy, and tags with signal-processing heuristics.
- A production version should replace or enrich those heuristics with MERT embeddings for mood, instrumentation, genre, and similarity.

### MuQ and MuQ-MuLan

MuQ targets self-supervised music representation learning, and MuQ-MuLan extends that into joint music-text retrieval. This is directly relevant to the detective clue path: a user might remember "sad piano pop, male vocal, 2010s" rather than having a clean clip.

Implementation translation:

- The MVP includes clue capture in the API shape and UI copy.
- The MVP now includes `semantic-hash-clap-bridge-v1`, a lightweight shared clue/catalog vector that proves the retrieval path locally.
- The next layer should replace that bridge with catalog audio and text clues embedded in a shared pretrained space, using MuQ-MuLan or CLAP-style retrieval.

### CLAP: Audio-Text Retrieval

CLAP-style audio-text embeddings are the research path for turning natural-language clues into search signals.

Implementation translation:

- Keep exact audio matching separate from clue/semantic search.
- Rank fusion should combine `fingerprint_score`, `embedding_score`, `clue_score`, and `semantic_clue_score`, instead of forcing one model to solve every case.

## Findings From The Current Downloaded Training Set

The local folder currently contains hundreds of MP3 tracks. The MVP indexes a fast recruiter-demo subset by default, while the indexer can be run in full-catalog mode. This set is enough for a persuasive workflow demo but not enough for research-grade retrieval claims. It is best used as:

- a custom catalog proving upload/index/match workflow,
- a sanity set for exact-recording matching,
- a seed set for augmentation experiments,
- a metadata and Producer Lens demo set.

Because the set consists of commercial full songs with clean MP3 encodings, the MVP should be evaluated honestly: a known clip from one catalog song should rank that song first; sped-up, pitch-shifted, phone-recorded, or heavily filtered clips are research-extension tests.

## Proposed Research Addition

Add a two-stage hybrid recognizer:

1. **Constellation hash gate**: fast exact-match retrieval with offset voting. This returns high precision for catalog recordings.
2. **Transformation-aware embedding reranker**: only when the hash gate is uncertain, compare MERT/MuQ-derived segment embeddings trained or calibrated with heavy augmentations.

The contribution is not "AI Shazam." It is a transparent hybrid: exact evidence when exact evidence exists, neural robustness when transformations break the classic assumptions, and clue-based search when audio is missing or ambiguous.

## MVP Clue-Ranking Bridge

The current MVP now includes a deliberately small clue-ranking bridge. Saved clue text is embedded into a compact local semantic vector and compared against catalog-wide track vectors built from metadata plus lightweight audio descriptors. This is not a substitute for pretrained CLAP or MuQ-MuLan, because its semantics are local and rule-guided. Its job is to make the detective workflow concrete today: clues become visible ranked suggestions beyond the first fingerprint candidates, while the research path remains a shared pretrained audio-text embedding model for true semantic clue retrieval.

## MVP Scope Boundary

The current MVP implements stage 1, a local spectral embedding bridge, and a local semantic clue bridge around the product experience. The pretrained version of stage 2 is specified but not bundled because it requires model weights, augmentation training, evaluation datasets, and more compute than the local app needs for a recruiter-facing demonstration.

For the current local evidence snapshot, see [MVP_EVALUATION.md](MVP_EVALUATION.md). That report is generated from the live index and should be refreshed after changing the catalog, fingerprint parameters, or clue-ranking logic.

For implementation scope and deferred architecture decisions, see [ARCHITECTURE_HANDOFF.md](ARCHITECTURE_HANDOFF.md).

## References

- Avery Wang, "An Industrial-Strength Audio Search Algorithm", ISMIR 2003.
- Singh et al., "Robust Neural Audio Fingerprinting using Music Foundation Models", arXiv:2511.05399, https://arxiv.org/abs/2511.05399.
- Li et al., "MERT: Acoustic Music Understanding Model with Large-Scale Self-supervised Training", arXiv:2306.00107, https://arxiv.org/abs/2306.00107.
- Zhu et al., "MuQ: Self-Supervised Music Representation Learning with Mel Residual Vector Quantization", arXiv:2501.01108, https://arxiv.org/abs/2501.01108.
- Wu et al., "Large-scale Contrastive Language-Audio Pretraining with Feature Fusion and Keyword-to-Caption Augmentation", arXiv:2211.06687, https://arxiv.org/abs/2211.06687.
