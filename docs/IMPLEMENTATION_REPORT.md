# BugLens — Implementation Report

**Date:** 2026-10-14
**Branch:** `feature/retrieval-integrations`
**Scope of this change set:** retrieval enrichment + service, the `ai/` LLM layer (Member 2),
Docker images (Member 2/3), the frontend build spec for Antigravity (Member 1), plus supporting
backend wiring and documentation.

> Nothing in this change set was committed. It is working-tree work on the branch above.

---

## 1. Summary of changes

### 1.1 Retrieval enrichment + service (Member 3)

The core product question is: *given a new bug report, find historical RCA / Jira / Confluence /
issue / PR records — including their **comments** and **previous fixes** — that may describe the same
problem.* Hybrid search indexes a single `body` field, so comments and previous fixes had to be
folded into it.

| Change | File |
|---|---|
| Fold `root_cause` / `previous_fix` / `fix` / `comments` (strings, lists, or `{author, body}` mappings) into a labelled body | `retrieval/indexing/enrichment.py` *(new)* |
| Wire enrichment into both JSON and CSV document parsers | `retrieval/indexing/loader.py` |
| Public `match_new_bug(title, description, *, repro_steps, stack_trace, top_k, conn)` + `build_query(...)` | `retrieval/service.py` *(new)* |
| Fail-fast DB connect so callers/tests don't hang when Postgres is down | `retrieval/db.py` (`connect(timeout=5)`) |
| Tests | `retrieval/tests/test_enrichment.py`, `retrieval/tests/test_service.py` *(new)* |

`enrich_body` is **purely additive**: a missing field contributes nothing, and existing seed rows are
unchanged (they carry a full `body` already).

### 1.2 `ai/` LLM layer (Member 2)

| Change | File |
|---|---|
| Provider-agnostic client: `call_llm` (one retry, `RATE_LIMITED` surfaced), `parse_json_object`, `plan_with_llm`, `get_planner` | `ai/llm/client.py` *(new)* |
| `OpenRouterProvider`, `OllamaProvider`, `LLMResult`, `ProviderError`, `get_provider` | `ai/llm/providers.py` *(new)* |
| Deterministic fallback entry point | `ai/llm/fallback.py` *(new)* |
| Standalone settings for the AI layer | `ai/config.py` *(new)* |
| Untrusted-data planner prompt, versioned (`v1`) | `ai/prompts/planner_prompt.py`, `ai/prompts/__init__.py` *(new)* |
| Graph gains an optional `planner` hook; `heuristic_plan` is the single offline implementation | `ai/workflows/investigation_graph.py` |
| Tests | `ai/tests/test_llm_client.py` *(new)* |

Design rules honoured: one provider chosen by `LLM_PROVIDER` (`heuristic` default); quota errors are
surfaced as `RATE_LIMITED` and fall back; token counts + latency logged, **keys never logged**; no
model-returned command is executed. A failed/invalid LLM plan **always** degrades to the
deterministic heuristic plan, so an investigation request never fails because of the model.

### 1.3 Backend wiring (Member 2)

| Change | File |
|---|---|
| Build the planner from settings and pass it to the graph | `backend/app/services/investigation_service.py` |
| LLM-related settings (`openrouter_model`, `openrouter_base_url`, `ollama_model`, `llm_timeout_seconds`) | `backend/app/core/config.py` |
| Fail-fast DB connect (bounds `is_reachable`, keeps `/health` responsive) | `backend/app/core/database.py` (`connection(timeout=5)`) |
| Planner-spy assertion updated for the new `planner=` kwarg | `backend/tests/test_investigations.py` |
| Request-body validation now returns the shared error envelope (`400 VALIDATION_ERROR`) instead of FastAPI's default `422 {"detail": [...]}` | `backend/app/main.py` |

Default behaviour is unchanged: with `LLM_PROVIDER=heuristic` (the default), `get_planner` returns
`None` and the deterministic plan is produced exactly as before.

### 1.4 Docker (Member 2/3)

| Change | File |
|---|---|
| FastAPI + retrieval + AI image (core + `db` deps only; `ml` excluded to stay small) | `docker/backend.Dockerfile` *(new)* |
| Vite + React + TS image (dev server, `npm ci` when a lockfile exists) | `docker/frontend.Dockerfile` *(new)* |
| Build-context exclusions (`.venv`, `node_modules`, datasets, secrets) | `.dockerignore` *(new)* |
| File table updated from "planned" to created | `docker/README.md` |

No secrets are baked into either image; `DATABASE_URL` / `OPENROUTER_API_KEY` / `VITE_API_BASE_URL`
are injected at runtime by `docker-compose.yml`. Each image also runs standalone (not only under
compose) and carries a `HEALTHCHECK`.

### 1.5 Frontend spec (Member 1)

| Change | File |
|---|---|
| Complete, self-contained build spec for Antigravity: stack, folder layout, exact TS types, API contract, hooks, screens, components, states, tests, acceptance criteria | `frontend/FRONTEND_BUILD_SPEC.md` *(new)* |
| Status updated to point at the spec | `frontend/README.md` |

**No frontend code was written** — per instruction, Member 1 will generate it with Antigravity from
`frontend/FRONTEND_BUILD_SPEC.md`.

---

## 2. Files added / changed

**Added**

```
ai/config.py
ai/llm/client.py
ai/llm/providers.py
ai/llm/fallback.py
ai/prompts/__init__.py
ai/prompts/planner_prompt.py
ai/tests/test_llm_client.py
retrieval/indexing/enrichment.py
retrieval/service.py
retrieval/tests/test_enrichment.py
retrieval/tests/test_service.py
docker/backend.Dockerfile
docker/frontend.Dockerfile
.dockerignore
frontend/FRONTEND_BUILD_SPEC.md
docs/IMPLEMENTATION_REPORT.md   (this file)
```

**Modified**

```
ai/workflows/investigation_graph.py        (planner hook + heuristic_plan)
backend/app/core/config.py                 (LLM settings)
backend/app/core/database.py               (connect timeout)
backend/app/main.py                        (shared validation-error envelope)
backend/app/services/investigation_service.py (planner wiring)
backend/tests/test_investigations.py       (planner-spy + validation assertions)
retrieval/db.py                            (connect timeout)
retrieval/indexing/loader.py               (enrichment wiring)
docker/README.md                           (files created)
frontend/README.md                         (status → spec)
```

---

## 3. Testing

### 3.1 Commands

```powershell
# from the repo root
.venv\Scripts\python.exe -m ruff check .          # lint
.venv\Scripts\python.exe -m pytest -o addopts="" -q  # full test suite
```

### 3.2 Results

| Check | Result |
|---|---|
| `ruff check .` | **All checks passed.** |
| `pytest` (full suite) | **74 passed, 5 skipped** in ~51s |
| Skipped tests | The 5 DB-backed `retrieval/tests/test_search.py` tests — they need a live PostgreSQL; they now **skip** (fast, bounded) instead of hanging. |
| Compose validation | `docker compose config -q` → **OK** |

New tests added in this change set:

- `ai/tests/test_llm_client.py` — provider selection + key guard, JSON parsing (fences/prose), retry,
  `RATE_LIMITED` surfacing, upstream-error exhaustion, plan validation + fallback, planner resolution,
  graph fallback and LLM-plan preference, `fallback_plan`.
- `retrieval/tests/test_enrichment.py` — comment shaping, labelled sections, additive-only behaviour.
- `retrieval/tests/test_service.py` — `build_query` joining, empty-query short-circuit, argument
  forwarding to `search_history`.

### 3.3 Live smoke test (in-memory repository, no Postgres required)

Run with `INVESTIGATION_REPOSITORY=memory` while Docker/Postgres was down:

| Step | Expected | Observed |
|---|---|---|
| `GET /api/v1/health` | 503, DB reported down | `503` `{database: down, llm: unconfigured}` |
| `POST /api/v1/investigations` | 201 | `201`, status `PENDING` |
| `GET /api/v1/investigations/{id}` | 200, steps | `200`, step list returned |
| `GET /api/v1/investigations/{id}/report` | 200, honest report | `200`; retrieval degraded to `[]`, `limitations` present |

This confirms graceful degradation: when the database is unreachable, retrieval returns no matches
(honest) rather than failing the request.

### 3.4 Frontend ↔ backend connectivity

The frontend spec (`frontend/FRONTEND_BUILD_SPEC.md`) was checked against the live API surface
(TestClient, in-memory repository). Results:

| Check | Result |
|---|---|
| Route paths (`/investigations`, `/investigations/{id}`, `/investigations/{id}/report`, base `/api/v1`) | **match** the spec's API client paths |
| Response field names for `InvestigationSummary` / `InvestigationStatusResponse` / `ReportResponse` | **match** the spec's TypeScript types |
| CORS preflight (`OPTIONS`, `Origin: http://localhost:5173`) | `200`, `access-control-allow-origin: http://localhost:5173` |
| CORS on actual responses | header present (`http://localhost:5173`) |
| Invalid body (`POST` with blank title) | `400` + shared envelope `{"error":{"code":"VALIDATION_ERROR","details":[…]}}` |
| Unknown id | `404` + `{"error":{"code":"NOT_FOUND"}}` |
| `VITE_API_BASE_URL` ↔ backend prefix | `http://localhost:8000/api/v1` ↔ `/api/v1` (compose + spec agree) |

**Fix applied:** request-body validation previously returned FastAPI's default
`422 {"detail": [...]}`, which the spec's `apiClient` (which parses only the shared envelope) would
have mishandled. `backend/app/main.py` now registers a `RequestValidationError` handler that emits the
documented `400 VALIDATION_ERROR` envelope, so every non-2xx response uses one shape.

---

## 4. Build & run

### 4.1 Local (without Docker)

```powershell
# 1. database (any way you like — container or local), then apply schema/seeds
docker compose up -d postgres

# 2. Python deps
.venv\Scripts\python.exe -m pip install -e ".[db,dev]"

# 3. run the API
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
#   health: http://localhost:8000/api/v1/health
#   docs:   http://localhost:8000/docs
```

### 4.2 Docker (full stack)

```powershell
docker compose build          # builds backend + frontend images
docker compose up             # postgres + backend + frontend
#   api:      http://localhost:8000/api/v1
#   frontend: http://localhost:5173
```

Set `OPENROUTER_API_KEY` (and `LLM_PROVIDER=openrouter`) to enable LLM planning; leave
`LLM_PROVIDER=heuristic` (default) for the deterministic offline planner.

> **Note:** `docker compose config` validated successfully, but the images could not be **built** in
> this environment because the Docker daemon (Docker Desktop) was not running. The Dockerfiles are
> standard multi-layer builds and the compose file references them correctly.

### 4.3 Frontend

The frontend source itself is generated separately (Antigravity) from
[`../frontend/FRONTEND_BUILD_SPEC.md`](../frontend/FRONTEND_BUILD_SPEC.md). Once generated:

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # tsc -b && vite build
npm test           # vitest
```

`docker/frontend.Dockerfile` builds this folder automatically under `docker compose`.

---

## 5. What each member can do next

| Member | Next step |
|---|---|
| **1 (Frontend)** | Hand `frontend/FRONTEND_BUILD_SPEC.md` to Antigravity; generate the app; wire `VITE_API_BASE_URL`; run `npm test`. |
| **2 (Backend + AI)** | Implement real background execution / `RUNNING` step transitions; wire the LLM planner behind `LLM_PROVIDER` in a live env; add an OpenRouter/Ollama integration test behind a marker. |
| **3 (Retrieval + DB)** | Land the comment/`previous_fix` columns into the importers so real data exercises the new enrichment; keep the DB-backed tests running in CI with Postgres. |
| **4 (Code intelligence + tests)** | Populate `sample_repo/` and `code_intelligence/` so `code_locations` / `test_runs` stop degrading to empty; extend the test sandbox image. |

---

## 6. Known limitations (unchanged or newly noted)

- **Code localization & test execution are not integrated** — `code_locations` and `test_runs` are
  empty and the report says so in `limitations`. (`code_intelligence/` is still README-only.)
- **LLM planning is off by default** (`LLM_PROVIDER=heuristic`) and only degrades to the heuristic
  plan; it has not been exercised against a live provider in this environment.
- **Retrieval evidence is similarity, not proof** — matches never imply a shared root cause.
- **The semantic (embedding) path needs the `ml` extra**, which the backend image intentionally
  omits; in the container retrieval uses keyword + fuzzy until `sentence-transformers` is installed.
- **Docker images were not built here** (daemon unavailable); visuals/health of the images are
  validated only by `docker compose config`.
