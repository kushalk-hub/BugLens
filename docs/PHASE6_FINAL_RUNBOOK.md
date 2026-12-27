# BugLens Phase 6 Final Runbook (Local, Verified)

## 1. Architecture overview
See `SYSTEM_ARCHITECTURE.md` for the current architecture. Summary:
- FastAPI backend (`/api/v1`) + React/Vite frontend.
- PostgreSQL + pgvector (`buglens`) for investigations and historical retrieval corpus.
- LangGraph investigation workflow with deterministic retrieval/planning.
- Local GPT-2 used only for labelled draft prose.
- Graphify/code intelligence for observed graph evidence and impact.
- Deterministic verification: isolated overlay + actual pytest + integrity + verdict.
- Human review required; no auto-merge. Draft PR creation is a real GitHub write operation.

## 2. Updated project structure (key paths)
```text
backend/                 FastAPI app, services, repositories, API routes
frontend/                React 19 + Vite 8 + Tailwind CSS 4 UI with route-level code splitting
ai/                      LangGraph workflow, LLM adapters (local GPT-2)
retrieval/               Hybrid search, embeddings, indexing
code_intelligence/       Graphify/AST, impact, patch agent, test runner, verification
database/                schema.sql + migrations (0010-0016)
scripts/                 migrate/load/CrashLab validation scripts
crashlab/                Separate CrashLab FastAPI app
docker/                  Dockerfiles
docs/                    Contracts, architecture, team/phase docs
sample_repo/             Pinned demo repo (has local tracked modifications; do not reset)
reports/                 CrashLab/live artifacts
```

## 3. Environment setup
Prereqs:
- Python 3.12+ (project uses `.venv`)
- Node/npm
- Docker Desktop (for compose stack)
- PostgreSQL/pgvector DB `buglens` (already present locally)

Configure `.env` (do not commit secrets):
```env
APP_ENV=development
APP_PORT=8000
DATABASE_URL=postgresql+psycopg://buglens:buglens_dev_password@localhost:5432/buglens
CORS_ALLOW_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:5175,http://127.0.0.1:5175

LLM_PROVIDER=local
LLM_MODEL=gpt2
GPT2_MODEL_PATH=C:\Users\kusha\.cache\huggingface\hub\models--gpt2\snapshots\607a30d783dfa663caf39e06633721c8d4cfcd7e
GPT2_DEVICE=cpu
GPT2_MAX_NEW_TOKENS=160
LLM_REQUEST_TIMEOUT_SECONDS=90

# Live observability for a host-run backend; Docker Compose sets service URLs itself.
PROMETHEUS_URL=http://localhost:9090
LOKI_URL=http://localhost:3100
```

## 4. Install
```powershell
# Python deps (if needed)
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt

# Frontend deps
cd frontend
npm install
```

## 5. Run commands

### Backend (host, uses local GPT-2 from .env)
```powershell
$env:PYTHONPATH='.'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

### Frontend
```powershell
cd frontend
$env:VITE_API_BASE_URL='http://127.0.0.1:8001/api/v1'
npm run dev -- --host 127.0.0.1 --port 5175
```

### Docker stack (safe reconcile, existing project/volume)
```powershell
docker compose -p buglens1 -f docker-compose.yml up -d
```
Validated ports/services:
- Postgres: `localhost:5432`
- Backend: `http://localhost:8000/api/v1` (health ok)
- Frontend: `http://localhost:5173`
- CrashLab: `http://localhost:8099`
- Prometheus: `http://localhost:9090`
- Loki: `http://localhost:3100`
- Alloy: internal log collector; Docker API is reached through a read-only socket proxy

## 6. API documentation
- Primary contract: `docs/api/API_CONTRACTS.md`
- Models: `shared/api_contracts/models.py`
- Enums: `shared/enums/`

Key endpoints:
- `POST /api/v1/investigations` create investigation
- `GET /api/v1/investigations/{id}` status
- `GET /api/v1/investigations/{id}/report` report (`gpt2_draft`, `workflow_trace`)
- `POST /api/v1/duplicates/check`, `POST/GET /api/v1/duplicates/decisions`
- `POST /api/v1/search`
- `GET /api/v1/graphify/meta`, `GET /api/v1/graphify/report`
- `GET /api/v1/investigations/{id}/impact`
- `POST /api/v1/investigations/{id}/propose`
- `POST /api/v1/investigations/{id}/verify`
- `POST /api/v1/investigations/{id}/review`
- `POST /api/v1/investigations/{id}/draft-pr` (real GitHub draft PR; writes a commit and pushes a branch)
- `GET /api/v1/metrics`, `/api/v1/risk/*`, `/api/v1/observability/*`, `/api/v1/crash-testing/results`

## 7. Test results (executed)
See `TESTING_REPORT.md` for full evidence. Final executed status:
- Pytest: `318 passed, 9 skipped, 16 warnings` (exit 0)
- Five Graphify CLI-dependent tests passed in the backend container (Graphify CLI 0.9.134).
- Frontend build: pass
- Frontend tests: `16 files / 70 tests passed`
- Live performance run: local GPT-2 loaded in 24.4s; first/warm drafts 6.2s/4.7s; complete investigation 58.7s; retrieval 2.7s; warm duplicate checks 4.1–5.7s; fix verification 4.2s; see `reports/performance_benchmark.json`.
- First duplicate request took 77.5s while the embedding model was cold; four concurrent warm checks completed in 5.7s total. Graph generation histogram measured 13.1s; the persisted graph fetch took 98ms.
- Live E2E: investigation completed; historical retrieval, Graphify and verification returned real data; Prometheus showed request counters and Loki returned collected backend logs. Draft PR was not created.
- Docker Compose: backend/frontend healthy; database preserved (`indexed_documents=42039`, 36 tables)

## 8. Known limitations
- Host `.venv` lacks Graphify CLI; its five CLI-dependent tests pass in Docker, where CLI 0.9.134 is installed. Two tests skip for Python 3.12, one PostgreSQL test has an unconditional skip, and one clean-tree test skips to preserve existing `sample_repo` changes.
- Prometheus request counters and Loki logs are live. Docker log discovery uses a socket proxy restricted to read-only container and network metadata.
- GPT-2 is CPU-bound on this host; measured cold load is 24.4s. The 90s generation timeout avoids the prior cold-load timeout.
- GitHub CLI/auth are available. Draft PR creation has not been invoked; it writes a commit and pushes a branch.
- `sample_repo` contains pre-existing local tracked modifications; do not reset. Verification uses isolated overlays.
- No code was committed/pushed.
