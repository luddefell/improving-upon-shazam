# Portfolio Submission Checklist

## Required before publishing

- [ ] Use only audio you own or have permission to distribute.
- [ ] Do not commit the local MP3 catalog, generated clips, uploads, case history, or fingerprint index.
- [ ] Replace repository/portfolio links and author details with your own.
- [ ] Run `make test` from the repository root.
- [ ] Run `make dev`, open `http://127.0.0.1:3000`, and verify both **Explore sample case** and one live upload.
- [ ] Capture a desktop hero screenshot and an evidence/Producer Lens screenshot for the portfolio card.
- [ ] Confirm the repository is public-safe with `git status` and a final secret scan.

## Recommended portfolio assets

1. Hero image: the split “Find the track. Show your work.” screen.
2. Product image: a ranked candidate with fingerprint and embedding evidence.
3. Technical image: the Producer Lens energy profile or architecture strip.
4. A 20–40 second screen recording of the guided sample or live known-clip flow.

## Deployment modes

### Frontend-only portfolio demo

Deploy `frontend-carbon` and direct reviewers to **Explore sample case**. The guided case is fictional and requires no backend or audio assets. Live uploads will remain unavailable until an API is configured.

### Full-stack live demo

Deploy FastAPI with ffmpeg, persistent storage, and a catalog you have distribution rights to. Set:

```text
API_PROXY_TARGET=https://your-api.example.com
SONG_DETECTIVE_CORS_ORIGINS=https://your-frontend.example.com
```

Keep upload and index storage outside the application image and set platform request-size limits to match the 50 MiB application limit.

## Repository cleanup note

The `.gitignore` prevents new local audio/runtime artifacts from being added. If an earlier commit already tracked generated files, remove them from Git's index before publishing while keeping the local copies:

```bash
git rm --cached application/data/fingerprint_index.pkl application/data/cases.json
git rm -r --cached application/data/uploads application/**/__pycache__
```

Review the staged deletion carefully before committing. If copyrighted audio ever existed in a published Git history, rewrite that history before making the repository public.
