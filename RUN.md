# Running BugLens

How to run the full BugLens stack (backend API + React frontend) on your machine.

BugLens is a **modular monolith**: a FastAPI backend served at `/api/v1` and a separately-run
React/Vite frontend. The database is PostgreSQL 16 + pgvector.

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

Starts `pgvector/pgvector:pg16`. On a **fresh** volume it also applies `database/schema.sql`.

### 3.2 Install backend dependencies and run the API

```powershell
# from the repo root
.venv\Scripts\python.exe -m pip install -e ".[db,dev]"
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

If you do not have a virtualenv yet:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[db,dev]"
```

Add `ml` for embedding-based semantic search: `pip install -e ".[db,dev,ml]"`.

### 3.3 Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

---

## 4. Load seed data

The schema is applied automatically on a fresh Postgres volume, but the historical documents
(RCAs, issues, pages) are loaded by a script:

```powershell
.venv\Scripts\python.exe scripts\load_seeds.py
```

Useful options:

```powershell
# a specific JSON/CSV corpus, limited rows, without embeddings
.venv\Scripts\python.exe scripts\load_seeds.py --seed data/processed/issues.csv --limit 200 --no-embed
```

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

The frontend image runs the Vite dev server and the backend image installs only the core + `db`
dependencies (no `ml` extra), so containerized retrieval uses keyword + fuzzy search.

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
| Health probe | http://localhost:8000/api/v1/health |
| Swagger / OpenAPI | http://localhost:8000/docs |

`GET /api/v1/health` returns `200` when the database is reachable and `503` (degraded) otherwise.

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
| LLM planning seems ignored | `LLM_PROVIDER=heuristic` is the default; set `openrouter` + a key to enable the model. |

---

For architecture and contracts, see [`README.md`](README.md),
[`docs/architecture/`](docs/architecture/), and [`docs/api/API_CONTRACTS.md`](docs/api/API_CONTRACTS.md).
