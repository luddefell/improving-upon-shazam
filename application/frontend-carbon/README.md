# Song Detective Portfolio Frontend

The primary Song Detective product surface: Next.js 15, React 19, TypeScript, IBM Carbon components, and a custom responsive investigation visual system.

## Run

Start FastAPI on port 8000, then:

```bash
npm ci
npm run dev
```

Open `http://127.0.0.1:3000`.

The browser calls same-origin `/api` paths. `next.config.mjs` proxies them to:

```text
API_PROXY_TARGET=http://127.0.0.1:8000
```

Set `NEXT_PUBLIC_API_BASE` only when the browser must call an external API URL directly. See `.env.local.example`.

## Reviewer flow

- **Explore sample case** loads a fictional, read-only evidence board without uploading audio.
- The sample's top candidate opens a complete guided Producer Lens.
- A connected FastAPI service enables real mystery-clip upload, reference-track indexing, saved cases, human clues, and live production analysis.

## Product states

- empty workbench
- processing
- match found
- uncertain match
- no match
- API offline
- request failure
- guided sample evidence
- Producer Lens complete

## Verification

```bash
npm run lint
npm run build
```

With the backend and a generated demo clip available:

```bash
npm run e2e:file-upload
```

Or start both services and run all Playwright specs with cleanup:

```bash
npm run e2e:local
```

The E2E flow covers real file upload, fingerprint/embedding evidence, clue reranking, uncertain/no-match rendering, and Producer Lens. The local runner restores case history and removes test uploads afterward.

## Deployment

The guided sample makes a frontend-only portfolio deployment useful even without audio rights or backend infrastructure. For a full-stack deployment, configure `API_PROXY_TARGET` to a FastAPI service that has ffmpeg, persistent storage, and a rights-cleared catalog.
