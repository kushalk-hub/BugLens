# Running BugLens

How to run the full BugLens stack (backend API + React frontend) on your machine.

BugLens is a **modular monolith**: a FastAPI backend served at `/api/v1` and a separately-run
React/Vite frontend. The database is PostgreSQL 16 + pgvector.

## Quick start (Windows PowerShell)

Run the database, backend, and frontend in three separate PowerShell terminals.

### 1. Configure `.env`

From the repository root:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

For local development, `.env` should include:

```dotenv
INVESTIGATION_REPOSITORY=postgres
DATABASE_URL=postgresql+psycopg://buglens:buglens_dev_password@localhost:5432/buglens
RETRIEVAL_EMBEDDINGS_ENABLED=true
SAMPLE_REPO_PATH=./sample_repo
CORS_ALLOW_ORIGINS=http://localhost:5173
LLM_PROVIDER=heuristic
```

`.env` is git-ignored. `INSTALL_ML=true` is only needed when building the Docker backend image.
For local vector retrieval, install the Python `ml` extra and make sure the sentence-transformers
model is cached. If it is cached and the machine cannot reach Hugging Face, set these in the backend
terminal before starting it:

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
```

### 2. Start PostgreSQL

In terminal 1, from the repository root:

```powershell
docker compose up -d postgres
docker ps --filter "name=buglens-postgres"
```

Wait for the container status to show `healthy`. An existing Postgres volume keeps its indexed
corpus; a fresh volume has the schema but no documents. Stop it with `docker compose stop postgres`
when finished; do not remove the volume.

### 3. Start the backend

In terminal 2, from the repository root:

```powershell
$env:PYTHONPATH = "."
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --env-file .env --port 8000
```

Keep the terminal open. `--env-file .env` makes `SAMPLE_REPO_PATH` available to code localization
and graph generation. If you do not have the virtual environment yet, create it and install local
dependencies from the root:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[db,dev,ml]"
```

### 4. Start the frontend

In terminal 3:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open <http://localhost:5173>, submit an investigation, and open its report. The backend is at
<http://localhost:8000>; Swagger is at <http://localhost:8000/docs>.

### 5. Check the app

Run these commands from any PowerShell terminal:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/api/v1/metrics
```

Health should report `database: ok`. Stop the frontend and backend with `Ctrl+C` in their
terminals. Stop Postgres with `docker compose stop postgres` to preserve its data.

The sections below cover migrations, seed loading, optional LLM setup, Docker mode, tests, and
troubleshooting.

---

## 1. Prerequisites

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.11+ | Backend (`backend/`, `ai/`, `retrieval/`) |
| Node.js / npm | Node 20+, npm 10+ | Frontend (`frontend/`) |
| Docker Desktop | Recent | PostgreSQL container (or the full stack) |
| OpenRouter API key | free tier, optional | Real LLM planning (`LLM_PROVIDER=openrouter`) |

The `ml` extra (torch / sentence-transformers) enables embedding-based semantic search. Without it,
retrieval automatically falls back to keyword + fuzzy search.

---

## 2. Create the environment file

```powershell
# from the repository root
Copy-Item .env.example .env
```

The defaults work for local development. `.env` is git-ignored. The frontend reads
`VITE_API_BASE_URL` (falling back to `http://localhost:8000/api/v1`, so no frontend `.env` is
strictly required for local dev).

---

## 3. Quick start

Run the database, then the backend, then the frontend (three terminals).

### 3.1 Start PostgreSQL

```powershell
docker compose up -d postgres
```

Starts `pgvector/pgvector:pg16`. On a **fresh** volume it also applies `database/schema.sql`. On an
existing volume, apply pending migrations instead (see [§4](#4-schema-migrations-and-seed-data)).

### 3.2 Install backend dependencies and run the API

```powershell
# from the repo root
.venv\Scripts\python.exe -m pip install -e ".[db,dev]"
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --env-file .env --reload --port 8000
```

If you do not have a virtualenv yet:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[db,dev]"
```

Add `ml` for embedding-based semantic search: `.venv\Scripts\python.exe -m pip install -e ".[db,dev,ml]"`.

### 3.3 Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

---

## 4. Schema migrations and seed data

A fresh Postgres volume has `database/schema.sql` applied automatically by the container's initdb.
An **existing** volume does not, so bring it up to date with the migration runner:

```powershell
.venv\Scripts\python.exe scripts\migrate.py          # apply what is pending (idempotent)
.venv\Scripts\python.exe scripts\migrate.py --check  # report only; exits 1 when pending
```

The historical documents (RCAs, issues, pages) are loaded by a script:

```powershell
.venv\Scripts\python.exe scripts\load_seeds.py
```

Useful options:

```powershell
# a specific JSON/CSV corpus, limited rows, without embeddings
.venv\Scripts\python.exe scripts\load_seeds.py --seed data/processed/issues.csv --limit 200 --no-embed
```

Both scripts print a per-source report (indexed / updated / skipped / failed) and exit non-zero if
anything failed — an empty index is never reported as success.

### Sync real Confluence pages (optional)

Requires `CONFLUENCE_BASE_URL` / `CONFLUENCE_EMAIL` / `CONFLUENCE_API_TOKEN` in `.env`; without them
the command fails fast instead of pretending it synced:

```powershell
.venv\Scripts\python.exe scripts\sync_confluence.py --spaces ENG,RCA
.venv\Scripts\python.exe scripts\sync_confluence.py --since 2026-01-01 --no-embed
.venv\Scripts\python.exe scripts\sync_confluence.py --spaces ENG --full --prune
```

Incremental by default; `--full --prune` removes pages that no longer exist upstream.

---

## 5. Run without PostgreSQL (in-memory mode)

Useful when Docker is unavailable. Investigations are kept in memory for the process lifetime and
retrieval returns no history (honest) instead of failing:

```powershell
$env:INVESTIGATION_REPOSITORY = "memory"
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

---

## 6. Enable the real LLM (optional)

The default `LLM_PROVIDER=heuristic` runs fully offline with a deterministic planner. To use a real
model, set these in `.env`:

```
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=your-free-tier-key
OPENROUTER_MODEL=openrouter/free
```

On a missing key, rate limit, or network error, BugLens automatically falls back to the heuristic
plan — an investigation never fails because of the model.

---

## 7. Run the full stack with Docker

```powershell
docker compose build     # build backend + frontend images
docker compose up        # postgres + backend + frontend
```

The backend container runs `python scripts/migrate.py` before starting, so an existing database
volume is upgraded on every boot (migrations are idempotent).

Since the demo work the container runs the **real product stack**, not the laptop
fallbacks:

| Setting | Container value | Why |
|---|---|---|
| `INVESTIGATION_REPOSITORY` | `postgres` (literal) | Investigations persist in Postgres. Literal on purpose: an untracked local `.env` may say `memory` for laptop runs, and interpolation would leak it into the container. |
| `SAMPLE_REPO_PATH` | `/app/sample_repo` | Code localisation, test execution and the graph need the repository; it is mounted read-only. |
| `BUGLENS_GRAPHIFY_DIR` | `/app/.buglens/graphify` | Graphify artifacts on the `buglens_graphify` named volume, so they survive a restart. |
| `LLM_REQUEST_TIMEOUT_SECONDS` / `LLM_MAX_RETRIES` | interpolated from `.env` | One attempt may take up to the timeout; the planner's worst case is `(1 + retries) × timeout`, which must stay under the workflow deadline. |

Production-style stack (nginx-served frontend build, same Postgres):

```powershell
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm backend python scripts/load_seeds.py --no-embed
docker compose -f docker-compose.yml -f docker-compose.prod.yml down
```

Frontend on <http://localhost:8080> (API proxied same-origin via nginx); backend direct on
<http://localhost:8000>.

### Verify the container is really on Postgres

```powershell
docker compose exec postgres psql -U buglens -d buglens -c "SELECT i.status, p.source FROM investigations i JOIN investigation_plans p ON p.investigation_id = i.id;"
docker compose exec postgres psql -U buglens -d buglens -c "SELECT count(*) FROM code_evidence;"
```

Both return rows for a completed investigation, and they survive `docker compose restart backend`.

### Tests

Backend tests stay **in-memory and hermetic** regardless of the container: `backend/tests/conftest.py`
overrides `LLM_PROVIDER`, blanks `OPENROUTER_API_KEY`, and swaps in
`InMemoryInvestigationRepository`, so `pytest` needs no database. `backend/tests/test_compose_config.py`
asserts the compose wiring above as static text, so the stack cannot silently regress.

By default the backend image installs only the core + `db` dependencies, so containerized retrieval
uses keyword + fuzzy search and reports the TF-IDF fallback honestly. To enable real vector search
(torch + sentence-transformers, a much larger image):

```powershell
docker compose build backend --build-arg INSTALL_ML=true
```

Or set `INSTALL_ML=true` in `.env` — the compose file forwards it as a build arg.

One-shot operations reuse the backend image:

```powershell
docker compose run --rm backend python scripts/migrate.py            # migrations only
docker compose run --rm backend python scripts/load_seeds.py          # index a seed corpus
docker compose run --rm backend python scripts/sync_confluence.py --spaces ENG
```

`database/` and `scripts/` are bind-mounted read-only, so corpora and migrations are always the ones
on disk — no image rebuild needed after editing them.

---

## 8. Tests and lint

### Backend

```powershell
# from the repo root
.venv\Scripts\python.exe -m ruff check .            # lint
.venv\Scripts\python.exe -m pytest -o addopts="" -q # tests
```

DB-backed retrieval tests are **skipped** unless PostgreSQL is running.

### Frontend

```powershell
cd frontend
npm test        # vitest (jsdom)
npm run build   # tsc -b && vite build
npm run lint    # eslint
```

---

## 9. Service URLs

| Service | URL |
|---|---|
| Frontend (React) | http://localhost:5173 |
| Backend API | http://localhost:8000/api/v1 |
| Health probe | http://localhost:8000/health |
| Swagger / OpenAPI | http://localhost:8000/docs |

`GET /health` returns `200` when the database is reachable and `503` (degraded) otherwise.

---

## 10. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `/health` returns `503` with `database: down` | Postgres is not running — `docker compose up -d postgres`. |
| Port `5432` already in use | Another Postgres is running — change `POSTGRES_PORT` in `.env`. |
| Backend import errors | Reinstall from the repo root: `pip install -e ".[db,dev]"`. |
| Frontend cannot reach the API | Check `VITE_API_BASE_URL` and that `CORS_ALLOW_ORIGINS` includes `http://localhost:5173`. |
| `npm install` fails behind a proxy | Configure the npm proxy; a `package-lock.json` is committed so `npm ci` works. |
| Reports show empty history / code locations | Expected when the DB is down, seeds are not loaded, or `code_intelligence/` is not integrated — the report lists these under `limitations`. |
| Search returns `[]` right after `docker compose up` | The stack ships the **schema only** — no documents. Load a corpus: `docker compose run --rm backend python scripts/load_seeds.py`. |
| `embedding_backend` reports `tfidf-fallback` | `sentence-transformers` is not installed (the default image). Rebuild with `INSTALL_ML=true` for real vector search — keyword/fuzzy search still works. |
| A retriever shows `FAILED` in `retrieval_methods` | That stage errored (see `failures`); the other stages still returned results. Check `pgvector`/`pg_trgm` extensions and the DB connection. |
| LLM planning seems ignored | `LLM_PROVIDER=heuristic` is the default; set `openrouter` + a key to enable the model. |

---

For architecture and contracts, see [`README.md`](README.md),
[`docs/architecture/`](docs/architecture/), and [`docs/api/API_CONTRACTS.md`](docs/api/API_CONTRACTS.md).
