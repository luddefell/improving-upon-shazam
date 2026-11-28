# Song Detective Next Steps

## Current Focus

Keep the FastAPI MVP working while moving toward:

1. a Carbon/Next.js recruiter-facing frontend,
2. cleaner ML orchestration,
3. future pretrained embedding-based clue and transformed-audio ranking.

## Completed MVP Foundation

- Downloaded MP3 catalog is used as the training set.
- Fast demo subset indexes 24 downloaded tracks by default.
- Uploaded reference tracks are always included in the index.
- Generated mystery clip flow exists through `scripts/make_demo_clip.py`.
- Detection cases persist to local JSON.
- Clues persist and produce metadata/fingerprint-based suggestions.
- Producer Lens returns BPM, key, energy curve, mood tags, genre hints, and production notes.
- Internal ML/audio endpoints exist under `/internal`.
- ML orchestration now has an explicit rank-fusion module in `song_detective/orchestration.py`.
- Local `spectral-stat-v1` embeddings are extracted for indexed tracks and query clips.
- Local `semantic-hash-clap-bridge-v1` clue/catalog embeddings are extracted for catalog-wide clue suggestions.
- Candidate ranking now fuses fingerprint, local embedding, and metadata clue scores when available.
- Clue suggestions now fuse semantic clue score with fingerprint, local embedding, and metadata overlap signals.
- Static and Carbon UIs show embedding counts and per-candidate embedding scores.
- Internal `analyze-track` supports both GET and POST during the FastAPI-first MVP phase.
- Carbon/Next.js portfolio interface is the primary product surface in `frontend-carbon`.
- Recruiter-safe guided case works without a backend or copyrighted audio.
- Same-origin Next.js proxy keeps deployment API configuration server-side.
- Audio uploads enforce supported extensions and a configurable 50 MiB streaming limit.
- MVP evidence is generated in `MVP_EVALUATION.md`.
- Research findings are captured in `RESEARCH_FINDINGS.md`.

## Immediate Next Steps

1. Capture final desktop/mobile screenshots and a short guided-demo recording for the portfolio page.
2. Deploy the frontend-only guided experience or connect a rights-cleared hosted catalog.
3. Add mocked component coverage around clue-suggestion edge cases.
4. Refresh `MVP_EVALUATION.md` after any scoring or orchestration change.
5. Replace or augment `semantic-hash-clap-bridge-v1` with pretrained CLAP when model weights are available.
6. Replace or augment `spectral-stat-v1` with MERT/MuQ adapters when model weights are available.

## Carbon Migration Plan

- Create a separate `frontend-carbon` app first.
- Use `@carbon/react` components for upload, tabs, data tables, inline notifications, progress indicators, and structured panels.
- Keep API calls pointed at the existing FastAPI endpoints.
- CORS is enabled for `http://127.0.0.1:3000` and `http://localhost:3000`.
- Surface fingerprint and embedding scores in ranked candidates and clue suggestions.
- Do not remove the static UI until the Carbon app can reproduce:
  - catalog stats,
  - catalog upload,
  - case creation,
  - match-found / uncertain / no-match states,
  - clue capture and suggestions,
  - Producer Lens.

## ML Orchestration Plan

- Preserve the classic Shazam-style fingerprint gate as the first stage.
- Preserve the local `spectral-stat-v1` embedding stage as an MVP bridge for model orchestration.
- Preserve the clue metadata scorer and `semantic-hash-clap-bridge-v1` semantic scorer as MVP bridges.
- Use `rank_candidates()` as the explicit rank-fusion object for candidate ranking.
- Persist orchestration metadata on each case so active and pending model stages are visible.
- Preserve placeholder fields for future model outputs:
  - `transformation_score`,
  - `semantic_clue_score`.
- Treat MERT/MuQ/pretrained CLAP integration as a model-service layer, not as UI logic.

## Verification Commands

```bash
python3 -m pytest application/tests
python3 -m py_compile application/song_detective/*.py application/scripts/*.py
cd application && /opt/anaconda3/bin/python scripts/smoke_mvp.py
cd application && /opt/anaconda3/bin/python scripts/smoke_demo_states.py
cd application && /opt/anaconda3/bin/python scripts/write_evaluation_report.py
cd application/frontend-carbon && npm run lint
cd application/frontend-carbon && npm run build
cd application/frontend-carbon && npm run e2e:file-upload
cd application/frontend-carbon && npm run e2e:local
```

## Last Verified

- Python tests: `19 passed`.
- Python compile check: passed.
- Static UI JavaScript syntax check: passed.
- MVP smoke: `Adele - Rolling in the Deep` matched at `0.99`.
- Local embedding stage: `24` indexed embeddings, `spectral-stat-v1`, top Adele query similarity `0.9758`.
- Demo states: `match_found` and `no_match` passed.
- Carbon typecheck: passed.
- Carbon production build: passed.
- ESLint and TypeScript checks: passed with no warnings.
- Frontend dependency audit: `0 vulnerabilities` after compatible Next.js/transitive security patches.
- Guided sample case and Producer Lens: browser verified with no console warnings.
- Same-origin API proxy: health `200`; invalid audio upload rejected with `400`.
- UI embedding visibility: static and Carbon surfaces show catalog embedding coverage and per-candidate embedding scores.
- Carbon file-upload E2E: passed with Playwright, including mystery clip upload, detection, clue save, clue suggestions, and Producer Lens.
- Carbon local E2E runner: passed; it starts FastAPI and Carbon, waits for readiness, runs Playwright, shuts both down, and restores local case/upload test data. Cleanup verification returned to `5` cases and `10` upload files.
- Carbon mocked state tests: added uncertain-match and no-match tests; Playwright lists `3` tests across `2` files. Execution of the expanded local E2E was deferred because elevated local browser/server permission was unavailable in this session.
- Carbon browser smoke: page renders catalog metrics, recent cases load from FastAPI, a saved `match_found` case opens, Producer Lens renders BPM/key/tags/energy bars, and clue capture saves/reranks suggestions.
