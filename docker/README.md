# docker/

Container definitions for local development and controlled test execution.

## Purpose

Provide reproducible builds and an isolated environment for running permitted tests.

## Files

| File | Purpose |
|---|---|
| `backend.Dockerfile` | FastAPI + retrieval + AI image (referenced by `docker-compose.yml`). Installs `pytest` so the subprocess test runner can execute the sample repo's tests in production, and `graphifyy` for the real Graphify-Labs code graph. |
| `frontend.Dockerfile` | Vite + React + TypeScript dev image (referenced by `docker-compose.yml`). |
| `frontend.prod.Dockerfile` | Production frontend: multi-stage Vite build -> nginx, with same-origin `/api` reverse proxy (referenced by `docker-compose.prod.yml`). |
| `nginx-frontend.conf` | Production nginx site config: SPA fallback, asset caching, `/api/` proxy to the backend container. |
| `sandbox.Dockerfile` | *(planned)* Minimal, network-restricted image used to run `pytest` on the sample repo. |
| `sandbox-entrypoint.sh` | *(planned)* Applies resource limits and runs the allow-listed test command. |

The backend image installs only the core + `db` dependencies; the heavy `ml`
extra (torch / sentence-transformers) is excluded so the image stays small and
retrieval falls back to keyword/fuzzy search. `docker-compose.yml` bind-mounts
the source for live reload, but each image also runs standalone. `.dockerignore`
at the repository root keeps `.venv`, `node_modules`, datasets and secrets out of
the build context — no secrets are baked into either image.

## Graphify-Labs

The backend image installs [`graphifyy`](https://github.com/Graphify-Labs/graphify)
(pinned to `>=0.9.91,<0.10`), the Graphify-Labs CLI. The backend drives it
**offline and deterministically**:

```
graphify extract <repo> --code-only --no-cluster --out <dir>
graphify cluster-only <dir> --no-label
```

`--code-only` is local AST extraction (no API key, no LLM), and `--no-label` keeps
community naming deterministic — without it, `cluster-only` calls the LLM labeller
whenever a backend key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, …) is present. The two
commands produce `<dir>/graphify-out/{graph.html,GRAPH_REPORT.md,graph.json}`.

Artifacts live on the `buglens_graphify` named volume mounted at
`/app/.buglens/graphify` (`BUGLENS_GRAPHIFY_DIR`), so they survive a backend restart.
Nothing is written into the analysed repository: `--out` points elsewhere, and
`sample_repo` is mounted read-only.

The page `graph.html` emits loads its `vis-network` layout engine from `unpkg.com`,
so the embedded view needs internet access in the browser. The report states this
next to the frame.

## Safety note

Local Docker is **convenience isolation**, not a security boundary for hostile code. Stronger
isolation (e.g. gVisor) is a documented future consideration, not a current claim.

## Rules

- No secrets baked into images; pass them at runtime via environment variables.
- The sandbox runs with restricted network and resource limits.

Owner: Member 2 (infrastructure lead); Member 4 collaborates on the sandbox.
