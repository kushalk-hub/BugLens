# BugLens

AI-powered defect investigation and fix verification platform.

BugLens turns a bug report into an evidence-backed investigation: it gathers historical defects, RCAs, issue context, and repository evidence; analyzes the current codebase; coordinates an investigation plan; executes only the allowed validation commands; and produces a structured report that separates confirmed evidence, hypotheses, and unknowns. A human always makes the final decision.

## Current project status

This repository is in a feature branch state with local work that is not intended to be merged directly into the currently connected remote branch.

### Local branch vs remote branch summary

The active branch is `docs/production-readme-update`. Compared with its tracked remote (`origin/docs/production-readme-update`) the local branch is:

- **13 commits ahead**
- **0 commits behind**

The additional work covers:

- Graphify and process-view investigation rendering
- Metrics API and frontend reporting screens
- Repository and investigation state enhancements
- The Bauhaus/Stitch frontend redesign (`frontend/src/components/bauhaus/` and `frontend/src/components/light/` primitives, rebuilt report / pipeline-canvas / repositories / submit pages, route map, and component tests)
- Production-style Docker overrides for the frontend/backend stack (`docker/frontend.prod.Dockerfile`, `docker/nginx-frontend.conf`)
- Updated .env and configuration handling for PostgreSQL-backed production runs
- Backend/retrieval hardening (LLM provider timeout, graceful retrieval-unavailable reporting)

This README is intentionally written for a new branch workflow so the documentation and setup changes remain isolated from the original remote branch until the branch is reviewed and pushed intentionally.

## Repository purpose

BugLens is designed to support a practical workflow:

1. Intake a bug or defect report.
2. Retrieve related historical issues and relevant code context.
3. Localize likely files and code regions.
4. Run only safe, allow-listed validation commands.
5. Assemble a structured report with evidence and confidence levels.
6. Present findings to a human for review and approval.

The system is intentionally structured as a modular app with separate concerns across:

- `backend/` — FastAPI app and orchestration
- `frontend/` — React UI
- `retrieval/` — search, indexing, and historical retrieval
- `code_intelligence/` — localization, parsing, and test execution
- `ai/` — investigation workflow and prompts
- `database/` — schema and migrations
- `shared/` — shared contracts and enums

## Production-ready Docker setup

This repository supports a production-style Docker setup using a PostgreSQL database and an nginx-served frontend build. The stack is started with the override file `docker-compose.prod.yml` on top of the base compose file.

### Prerequisites

- Docker Desktop or Docker Engine installed
- Docker Compose available
- A local copy of this repository
- Optional: `OPENROUTER_API_KEY` if you want to use the real LLM provider instead of the heuristic fallback

### 1) Create environment variables

Copy the example file:

```bash
cp .env.example .env
```

Then review and update the values for your local environment, especially:

- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `LLM_PROVIDER`
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`
- `CORS_ALLOW_ORIGINS`

The default production override expects a Postgres-backed application and uses a same-origin frontend API flow.

### 2) Start the production-style stack

From the repository root:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

This starts:

- PostgreSQL on `localhost:5432`
- Backend API on `localhost:8000`
- Frontend served via nginx on `http://localhost:8080`

### 3) Check the service status

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

Expected behavior:

- `postgres` healthy
- `backend` running
- `frontend` running and serving the built app

### 4) Validate the app

Frontend:

```text
http://localhost:8080
```

Backend health:

```bash
curl http://localhost:8000/api/v1/health
```

### 5) Stop the stack

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml down
```

If you want to remove the database volume as well:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml down -v
```

## Local development vs production-style run

### Local development

Use the default compose file when you want the dev frontend and live source mounting:

```bash
docker compose up -d --build
```

Then open:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`

### Production-style run

Use the production override when you want:

- nginx-served production frontend build
- same-origin `/api` proxying
- PostgreSQL-backed runtime configuration
- closer alignment with deployment behavior

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

## Branching and commit workflow

This change is meant to stay on a new branch instead of the currently connected remote branch.

Create a new branch before committing the README update:

```bash
git checkout -b docs/production-readme-update
```

Then commit only the README change (or the docs subset you want):

```bash
git add README.md
git commit -m "docs: add production docker setup and branch workflow note"
```

When the branch is ready, push it explicitly to the remote repository:

```bash
git push -u origin docs/production-readme-update
```

Do not merge or push directly into the existing connected remote branch unless the team explicitly requests it.

## Quick start for this repo

### Python and package setup

```bash
python -m venv .venv
./.venv/Scripts/Activate.ps1   # Windows PowerShell
python -m pip install --upgrade pip
pip install -e .
```

### Run the backend

```bash
uvicorn backend.app.main:app --reload
```

### Run the frontend

```bash
cd frontend
npm install
npm run dev
```

## Notes

- The demo runtime may use SQLite/heuristic logic in some workflows, but the production-oriented configuration here uses PostgreSQL and the production override compose file.
- Docker is for local deployment simulation and controlled environment setup; it is not a substitute for the full production hardening plan.
- Some settings are optional and should be filled in only when needed for real LLM or integration access.

## Relevant files

- `docker-compose.yml` — local development stack
- `docker-compose.prod.yml` — production override stack
- `.env.example` — base environment configuration
- `docker/README.md` — Docker-specific notes
- `docs/decisions/0006-demo-runtime.md` — demo architecture rationale

This README is intended to make the current branch state, the local-vs-remote change summary, and the production Docker steps clear for anyone pulling or reviewing a newly created branch from this repository.