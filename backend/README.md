# backend/ — FastAPI application & investigation coordinator

Status: **Implemented (MVP).** `GET /health`, `POST /investigations`,
`GET /investigations/{id}`, `GET /investigations/{id}/report`, and the Jira/GitHub webhook intakes
exist. Storage is PostgreSQL by default (`InvestigationRepository`; in-memory for tests/demos).
History retrieval is wired in; code localization and test execution are not yet integrated.

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder is the primary home for the one(s) marked for
Member 2. Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 2):** the **FastAPI side of Workstream 1** (app skeleton, `/api/v1` routes,
`/health`, error envelope, coordination) and **report assembly in Workstream 4**; you support the
orchestration in Workstream 3.

## A. Purpose

The backend is the application's entry point and **coordinator**. It validates incoming requests,
runs the investigation workflow, delegates to the retrieval / code-intelligence / AI modules, and
assembles the final report. It owns the HTTP API and error handling but **not** the internals of the
other modules.

## B. Responsibilities

- FastAPI application, routing, and the `/api/v1` surface.
- Pydantic request validation and response models (from `shared/api_contracts/`).
- Investigation service: create, persist, and track investigation state.
- Coordination: call retrieval → code intelligence → AI → test runner → report builder in order.
- Consistent error handling via `shared/errors` (the single error envelope).
- Investigation state and workflow transitions.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `app/` | Application package root; `main.py` builds the FastAPI app. |
| `app/api/` | HTTP routes grouped by version (`v1/`): investigations, webhooks, health. |
| `app/core/` | Cross-cutting concerns: settings/config, logging, DB connection, workflow state. |
| `app/schemas/` | Backend-specific Pydantic models when they are not shared (rare — prefer `shared/`). |
| `app/services/` | Business coordination: `investigation_service.py` orchestrates the modules. |
| `app/dependencies/` | FastAPI dependency providers (DB session, settings, auth/webhook verification). |
| `tests/` | API and service tests. |

## D. Files to create

| Suggested file | Contains |
|---|---|
| `app/main.py` | `create_app()`, router registration, exception handlers, `/health`. |
| `app/api/v1/health.py` | `GET /api/v1/health`. |
| `app/api/v1/investigations.py` | `POST /investigations`, `GET /{id}`, `GET /{id}/report`. |
| `app/api/v1/webhooks.py` | `POST /webhooks/jira`, `POST /webhooks/github`. |
| `app/core/config.py` | Settings loaded from environment (pydantic-settings). |
| `app/core/database.py` | Connection/pool setup; health probe. |
| `app/core/state.py` | Investigation state + step tracking. |
| `app/core/logging.py` | Structured logging with secret redaction. |
| `app/services/investigation_service.py` | Orchestration of the workflow. |
| `app/dependencies/__init__.py` | `get_settings`, `get_db`. |
| `tests/test_health.py`, `tests/test_investigations.py` | API tests. |

> **Packaging:** a single root `pyproject.toml` installs this package. Run from the repo root with
> `uvicorn backend.app.main:app --reload`.

## E. Inputs

- HTTP requests from the frontend and webhooks.
- Return values from the public functions of `retrieval/`, `code_intelligence/`, and `ai/`.

## F. Outputs

- JSON responses matching `shared/api_contracts/models.py`.
- Persisted investigation state (via the database module's access layer).
- The assembled `ReportResponse`.

## G. Module interfaces

- **Consumes:** `retrieval.search_history(...)`, `code_intelligence.localize(...)` /
  `run_tests(...)` / `extract_evidence(...)`, `ai.run_investigation(...)`.
- **Exposes:** the REST API only. It never imports another module's internal files.
- All cross-module types come from `shared/`.

## H. Dependencies

- Runtime: FastAPI, Pydantic, pydantic-settings, httpx.
- Modules: `shared/`, `retrieval/`, `code_intelligence/`, `ai/`, `database/`.
- Infra: PostgreSQL (through the retrieval/database layer).

## I. Testing responsibilities

- `/api/v1/health` returns `200` and reports component status.
- `POST /investigations` validates input and returns `201` with an id.
- `GET /investigations/{id}` returns step progress; unknown id → `404`.
- `GET .../report` returns `409` before completion, `200` after.
- Webhook endpoints reject bad signatures (`401`) and dedupe duplicates (`202` with
  `duplicate: true`).

## J. Do not implement here

- No embeddings, search ranking, or SQL for retrieval (Member 3).
- No code parsing or subprocess test execution (Member 4).
- No prompt text or LangGraph graph definitions (Member 2 in `ai/`, kept separate).
- No verdict logic duplication — call the reporting module's deterministic function.

## K. Team ownership

- **Primary owner:** Member 2 (Backend & AI Workflow).
- **Collaborators:** Member 3 (DB access, webhooks), Member 4 (module return types).
