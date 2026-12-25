# BugLens

AI-powered defect investigation and fix verification platform.

BugLens turns a bug report into an evidence-backed investigation: it gathers historical defects, RCAs, issue context, and repository evidence; analyzes the current codebase; coordinates an investigation plan; executes only the allowed validation commands; and produces a structured report that separates confirmed evidence, hypotheses, and unknowns. A human always makes the final decision.

## Current project status

This repository is in a feature branch state with local work that is not intended to be merged directly into the currently connected remote branch.

### Local branch vs remote branch summary

Compared with the current tracked remote branch (`origin/required_test`), the local branch includes additional work around:

- Graphify and process-view investigation rendering
- Metrics API and frontend reporting screens
- Repository and investigation state enhancements
- Production-style Docker overrides for the frontend/backend stack
- Updated .env and configuration handling for PostgreSQL-backed production runs
- Frontend UI changes for reports, repo pages, and investigation views

This README is intentionally written for a new branch workflow so the documentation and setup changes remain isolated from the original remote branch until the branch is reviewed and pushed intentionally.

## Repository purpose

BugLens is designed to support a practical workflow:

1. **Intake** a bug or defect report.
2. **Retrieve** related historical issues and relevant code context.
3. **Localize** likely files and code regions.
4. **Run** only safe, allow-listed validation commands.
5. **Assemble** a structured report with evidence and confidence levels.
6. **Present** findings to a human for review and approval.

The system is intentionally structured as a modular app with separate concerns across:

- `backend/` — FastAPI app and orchestration
- `frontend/` — React UI
- `retrieval/` — search, indexing, and historical retrieval
- `code_intelligence/` — localization, parsing, and test execution
- `ai/` — investigation workflow and prompts
- `database/` — schema and migrations
- `shared/` — shared contracts and enums

## Key Features

- **Evidence-based investigations**: Automatically gather historical defects, RCAs, and code context
- **Code intelligence**: AST-based parsing, symbol indexing, and test localization
- **Safe execution**: Allow-listed validation commands only; no arbitrary code execution
- **Structured reports**: Separate confirmed evidence, hypotheses, and unknowns with confidence levels
- **Human-in-the-loop**: Final decision always made by a human reviewer
- **Modular architecture**: Clean separation of concerns for maintainability
- **Production-ready Docker**: PostgreSQL-backed, nginx-served frontend, same-origin API proxying

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         BugLens Platform                             │
├─────────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐            │
│  │  Frontend │  │  Backend  │  │Retrieval │  │    AI    │            │
│  │  (React)  │◄─►│ (FastAPI) │◄─►│  (Search)│◄─►│(Investig.)│            │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘            │
│       │           │           │           │                         │
│       ▼           ▼           ▼           ▼                         │
│  ┌──────────────────────────────────────────────────────────┐       │
│  │                    Code Intelligence                        │       │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────────────┐  │       │
│  │  │ Parsing │ │ Graph   │ │Symbols  │ │ Test Runner     │  │       │
│  │  │ (AST)   │ │ Builder │ │ Localize│ │ (Allow-listed)  │  │       │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────────────┘  │       │
│  └──────────────────────────────────────────────────────────┘       │
│       │                                                             │
│       ▼                                                             │
│  ┌──────────────┐  ┌──────────────┐                                 │
│  │  PostgreSQL  │  │   Sandbox    │  (planned)                      │
│  │  (Primary)   │  │  (Isolated)  │                                 │
│  └──────────────┘  └──────────────┘                                 │
└─────────────────────────────────────────────────────────────────────┘
```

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

## API Documentation

When the backend is running, API documentation is available at:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

### Key API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/health` | GET | Health check |
| `/api/v1/investigations` | POST | Create new investigation |
| `/api/v1/investigations/{id}` | GET | Get investigation details |
| `/api/v1/investigations/{id}/report` | GET | Get structured report |
| `/api/v1/repositories` | POST | Register repository |
| `/api/v1/repositories/{id}/index` | POST | Trigger code indexing |
| `/api/v1/search` | POST | Search historical issues/code |

## Testing

### Run all tests

```bash
# From repository root
python -m pytest

# With coverage
python -m pytest --cov=backend --cov=retrieval --cov=code_intelligence

# Specific test modules
python -m pytest backend/tests/
python -m pytest retrieval/tests/
python -m pytest code_intelligence/tests/
```

### Test categories

- **Unit tests**: Fast, isolated tests for individual components
- **Integration tests**: Cross-module tests (require running services)
- **Contract tests**: API contract validation

### Sandbox tests (planned)

For isolated test execution in a restricted container:

```bash
# Requires sandbox.Dockerfile and sandbox-entrypoint.sh
docker compose -f docker-compose.yml -f docker-compose.sandbox.yml run sandbox
```

## Project Structure

```
BugLens/
├── ai/                    # Investigation workflow, prompts, LLM integration
├── backend/               # FastAPI application
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Configuration, security
│   │   ├── models/        # Database models
│   │   ├── services/      # Business logic
│   │   └── main.py        # App entry point
│   └── tests/
├── code_intelligence/     # Code analysis, localization, test execution
│   ├── parsing/           # AST parsing, indexing
│   ├── graph/             # Code graph construction
│   ├── symbols/           # Symbol resolution, localization
│   ├── test_runner/       # Allow-listed test execution
│   ├── change_impact/     # Change impact analysis
│   ├── patch_agent/       # Delegated patch agent (optional)
│   ├── pr/                # PR analysis
│   ├── verification/      # Fix verification
│   └── tests/
├── database/              # Schema, migrations, seed data
├── docker/                # Dockerfiles, docker-compose configs
├── frontend/              # React + TypeScript + Vite application
│   ├── src/
│   │   ├── components/    # Reusable UI components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API clients
│   │   └── hooks/         # Custom React hooks
│   └── tests/
├── retrieval/             # Search, indexing, historical retrieval
│   ├── semantic/          # Semantic search (optional ML extra)
│   ├── keyword/           # Keyword/fuzzy search
│   └── tests/
├── shared/                # Shared contracts, enums, utilities
├── docs/                  # Documentation, architecture decisions
├── docker-compose.yml          # Development stack
├── docker-compose.prod.yml     # Production override
├── docker-compose.sandbox.yml  # Sandbox override (planned)
├── .env.example                # Environment template
├── pyproject.toml              # Python project config
└── README.md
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
# source .venv/bin/activate    # macOS/Linux
python -m pip install --upgrade pip
pip install -e .
```

### Optional: patch-agent integration

The delegated patch agent is optional and is not required for the normal investigation pipeline. Install its dependencies only when you need it:

```bash
pip install -e ".[patch-agent]"
```

This pulls in `smolagents` (with the LiteLLM model backend), which is intentionally kept out of the default install to keep it lightweight. Tests that exercise the patch-agent adapters skip with an explanatory message when the extra is absent.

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

## Environment Configuration

### Required for Production

| Variable | Description | Example |
|---|---|---|
| `POSTGRES_USER` | Database username | `buglens` |
| `POSTGRES_PASSWORD` | Database password | `secure_password` |
| `POSTGRES_DB` | Database name | `buglens` |
| `LLM_PROVIDER` | `openrouter` or `heuristic` | `openrouter` |
| `OPENROUTER_API_KEY` | API key for LLM provider | `sk-or-...` |

### Optional

| Variable | Description | Default |
|---|---|---|
| `OPENROUTER_MODEL` | Model identifier | `anthropic/claude-3.5-sonnet` |
| `CORS_ALLOW_ORIGINS` | Comma-separated origins | `http://localhost:5173,http://localhost:8080` |
| `ENVIRONMENT` | `development` or `production` | `development` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `SECRET_KEY` | JWT signing key (production) | *(generate secure key)* |

## Notes

- The demo runtime may use SQLite/heuristic logic in some workflows, but the production-oriented configuration here uses PostgreSQL and the production override compose file.
- Docker is for local deployment simulation and controlled environment setup; it is not a substitute for the full production hardening plan.
- Some settings are optional and should be filled in only when needed for real LLM or integration access.
- The `ml` extra (torch, sentence-transformers) is not installed by default to keep images small; semantic search falls back to keyword/fuzzy search.

## Relevant files

- `docker-compose.yml` — local development stack
- `docker-compose.prod.yml` — production override stack
- `.env.example` — base environment configuration
- `docker/README.md` — Docker-specific notes
- `docs/decisions/0006-demo-runtime.md` — demo architecture rationale

## Contributing

1. Create a feature branch from `main`
2. Make your changes with clear, focused commits
3. Run tests: `python -m pytest`
4. Ensure code passes linting: `ruff check .` (or project linter)
5. Open a Pull Request with a clear description
6. Request review from relevant team members

### Commit Message Convention

Follow conventional commits:

```
feat: add new investigation rendering
fix: resolve database connection leak
docs: update docker setup instructions
refactor: simplify graph builder API
test: add contract tests for search API
```

## Troubleshooting

### Common Issues

**Port already in use**
```bash
# Find and kill process on port
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# macOS/Linux
lsof -i :8000
kill -9 <PID>
```

**Database migration failures**
```bash
# Reset database
docker compose down -v
docker compose up -d
# Run migrations manually if needed
docker compose exec backend alembic upgrade head
```

**Frontend build failures**
```bash
# Clean install
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

**Docker build cache issues**
```bash
docker compose build --no-cache
docker system prune -f
```

## Team Collaboration: Shared Backend

Run the BugLens backend on one machine (host) and have teammates connect their local frontends to it. See [docker/README.md#team-collaboration-shared-backend-setup](docker/README.md#team-collaboration-shared-backend-setup) for detailed instructions.

### Quick Setup

**Host (Backend Owner):**
```bash
# 1. Find your LAN IP
ipconfig  # Windows

# 2. Update .env with team CORS origins
CORS_ALLOW_ORIGINS=http://localhost:5173,http://192.168.1.10:5173,http://192.168.1.11:5173

# 3. Open firewall (Admin PowerShell)
New-NetFirewallRule -DisplayName "BugLens Backend" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow

# 4. Start backend
docker compose up -d postgres backend
```

**Teammates (Frontend Consumers):**
```bash
# In their frontend project
echo "VITE_API_BASE_URL=http://192.168.1.10:8000/api/v1" > .env
npm install
npm run dev -- --host 0.0.0.0
```

### Embedding Compatibility

The shared backend uses pgvector embeddings for search. Teammates' queries use the host's `EMBEDDING_MODEL` — **no re-embedding needed** as long as the model matches what's stored in the database.

| Setting | Must Match Stored Embeddings |
|---------|------------------------------|
| `EMBEDDING_MODEL` | Yes |
| `EMBEDDING_DIM` | Yes |

## License

This project is proprietary. All rights reserved.

---

This README is intended to make the current branch state, the local-vs-remote change summary, and the production Docker steps clear for anyone pulling or reviewing a newly created branch from this repository.
## Crash testing (Module 14)

A controlled local CrashLab app and runner are included for real failure reproduction:

`powershell
='.'
='memory'
='false'
.\.venv\Scripts\python.exe scripts/run_crash_tests.py
`

Outputs:
- CRASH_TESTING_REPORT.md
- eports/crash_test_results.json

## New API endpoints (added)

- POST /api/v1/duplicates/check � explainable duplicate/similarity candidates (hybrid retrieval; graceful "unknown" when index unavailable)
- GET /api/v1/observability/overview � Prometheus/Loki overview (live when configured, explicit simulation fallback)
- GET /api/v1/observability/metrics � metrics (live/simulated)
- GET /api/v1/observability/logs � logs (live/simulated)
- GET /api/v1/risk/project � transparent rule-based project release risk
- GET /api/v1/risk/investigations/{id} � transparent rule-based investigation risk
