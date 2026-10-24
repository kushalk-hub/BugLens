# BugLens

AI-powered defect investigation and fix verification platform.

BugLens turns a bug report into an evidence-backed investigation: it gathers historical defects, RCAs, issue context, and repository evidence; analyzes the current codebase; coordinates an investigation plan; executes only the allowed validation commands; and produces a structured report that separates confirmed evidence, hypotheses, and unknowns. A human always makes the final decision.

## Current project status

This branch (`feat/stage1-platform`) extends the existing investigation pipeline with:

- **Stage 1 platform**: structured bug intake, Developer Confluence, proactive risk analysis, and a registry that clones and indexes public GitHub repositories.
- **Human-approved fix flow**: revision-pinned analysis, candidate patch generation and verification, a recorded human review decision, and creation of a **draft** GitHub pull request. BugLens never merges or deploys.
- **Durable investigation state**: plans, historical evidence, candidate patches and impact analyses are persisted in PostgreSQL so they survive worker restarts and multi-worker API deployments.
- **Revision-aware code intelligence**: graph and localization paths are repository-relative, and analysis runs against a disposable checkout of the pinned revision.
- **Runtime setup**: the backend image includes Git and the GitHub CLI, fixture repositories are mounted into the container, and Compose defines named volumes for graph artifacts and cloned repositories.

Stage-specific details live in [`docs/STAGE1_PLATFORM.md`](docs/STAGE1_PLATFORM.md) and
[`docs/REAL_FIX_AND_GITHUB_FLOW.md`](docs/REAL_FIX_AND_GITHUB_FLOW.md). The setup below is the
supported path for a fresh clone.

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

## Stage 1 platform

Three additive sections sit on top of the existing investigation workflow:

| Section | Route | What it does |
|---|---|---|
| Bug Investigation | `/investigate` | Structured intake (severity, expected/actual behavior, affected service, environment, runtime window) persisted in `bug_reports`. |
| Developer Confluence | `/confluence` | Generates Markdown from a completed investigation report, then supports internal review, publish and unpublish. |
| Proactive Risk Analysis | `/risk` | Deterministic score from the indexed defect corpus, test outcomes and code graph, with every driver and weight shown. |
| Repository registry | `/repositories` | Registers a public GitHub URL, clones/fetches it into a named volume, and indexes its Python code graph. Reindexing the same revision is idempotent. |

The demo walkthrough (BL-001 investigation, repository connection, documentation generation and
risk analysis) is documented in [`docs/STAGE1_PLATFORM.md`](docs/STAGE1_PLATFORM.md).

## Real fix and GitHub draft PR flow

The report page supports a human-approved fix loop:

1. **Generate patch** — the configured patch agent proposes a unified diff from the pinned source context.
2. **Verify candidate** — the diff is applied in a disposable checkout and compared with the baseline revision. Verification is `VERIFIED`, `NOT_VERIFIED`, or `NEEDS_REVIEW`.
3. **Human review** — a reviewer records `APPROVED` in the review queue.
4. **Create GitHub draft PR** — BugLens pushes a `buglens/fix-<investigation-id>` branch and opens a **draft** pull request containing the context pack, tests, impact and limitations.

The draft PR action is disabled unless a candidate patch exists, verification is `VERIFIED`, and the
stored review decision is `APPROVED`; the backend re-checks all three conditions. Missing GitHub
configuration fails closed without creating a branch or PR.

Configure the flow in `.env`:

```dotenv
LLM_PROVIDER=openrouter
PATCH_AGENT_PROVIDER=llm
OPENROUTER_API_KEY=<your OpenRouter key>
GITHUB_TOKEN=<fine-grained token for the target repository>
GITHUB_DEFAULT_REPO=OWNER/REPOSITORY
```

The token needs repository metadata read access, contents read/write, and pull requests
read/write, scoped to the repository that will receive the PR. `GITHUB_DEFAULT_REPO` must contain
the same source paths as the code BugLens analyzed. Without LLM/GitHub configuration the system
degrades to the deterministic heuristic patch agent and refuses draft PR creation rather than
fabricating one. See [`docs/REAL_FIX_AND_GITHUB_FLOW.md`](docs/REAL_FIX_AND_GITHUB_FLOW.md).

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
- `LLM_PROVIDER` (`heuristic` or `openrouter`)
- `PATCH_AGENT_PROVIDER` (`heuristic` or `llm`)
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`
- `GITHUB_TOKEN` and `GITHUB_DEFAULT_REPO` (only for the draft PR flow)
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
| `/api/v1/investigations/{id}/propose` | POST | Generate a candidate patch (no apply/commit) |
| `/api/v1/investigations/{id}/verify` | POST | Verify the candidate in a disposable checkout |
| `/api/v1/investigations/{id}/review` | POST | Record `APPROVED`, `REJECTED`, or `CHANGES_REQUESTED` |
| `/api/v1/investigations/{id}/draft-pr` | POST | Create a draft GitHub PR (gated by verification and review) |
| `/api/v1/repositories` | GET/POST | List or register public GitHub repositories |
| `/api/v1/repositories/{id}/index` | POST | Trigger clone/fetch and code indexing |
| `/api/v1/documentation` | GET/POST | List or generate Developer Confluence pages |
| `/api/v1/documentation/{id}/publish` | POST | Publish a page internally |
| `/api/v1/risk/analyze` | POST | Run and persist a proactive risk analysis |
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

# Frontend
cd frontend && npm test && npm run build
```

With the Docker stack running, the same suites can be executed inside the backend container:

```bash
docker exec buglens1-backend-1 sh -c 'cd /app && python -m pytest backend/tests ai/tests shared/tests'

# Code-intelligence suites that need DB/Docker side effects are excluded by design
docker exec buglens1-backend-1 sh -c 'cd /app && python -m pytest code_intelligence/tests \
  --ignore=code_intelligence/tests/test_change_impact.py \
  --ignore=code_intelligence/tests/test_graphify_to_db.py \
  --ignore=code_intelligence/tests/test_persisted_graph.py \
  --ignore=code_intelligence/tests/test_sandbox_runner.py \
  --ignore=code_intelligence/tests/test_sandbox_policy.py'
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

Create a feature branch from the current integration branch, keep commits focused, and push the
branch explicitly:

```bash
git checkout -b feat/stage1-platform
# ... make changes ...
git add <paths>
git commit -m "feat(scope): concise summary"
git push -u origin feat/stage1-platform
```

Do not push directly to a shared integration branch unless the team explicitly requests it. Open a
pull request and let another person review the diff and the test evidence.

## Quick start for this repo

### Restore the bundled fixture Git history

Revision-pinned analysis and verification need the fixture repositories to be real Git
repositories. Git cannot commit a nested `.git` directory, so both fixture histories ship as
bundles:

- `sample_repo/history.bundle` — the BL-001 `tinyroute` fixture analyzed by investigations.
- `sample_repos/buglens-demo-app.bundle` — the synthetic DEMO-001/002/003 app used by the Stage 1 walkthrough.

From the repository root (PowerShell):

```powershell
# BL-001 fixture: required by investigations and verification
git init sample_repo
git -C sample_repo fetch "$(Resolve-Path sample_repo/history.bundle)" `
  "+refs/heads/*:refs/remotes/fixture/*" "+refs/tags/*:refs/tags/*"
git -C sample_repo checkout -f -B baseline refs/tags/baseline

# Stage 1 demo app
git init sample_repos/buglens-demo-app
git -C sample_repos/buglens-demo-app fetch "$(Resolve-Path sample_repos/buglens-demo-app.bundle)" `
  "+refs/heads/*:refs/remotes/fixture/*" "+refs/tags/*:refs/tags/*"
git -C sample_repos/buglens-demo-app checkout -f -B main refs/remotes/fixture/main
```

On macOS/Linux, use the bundle path directly:

```bash
git init sample_repo
git -C sample_repo fetch "$PWD/sample_repo/history.bundle" \
  '+refs/heads/*:refs/remotes/fixture/*' '+refs/tags/*:refs/tags/*'
git -C sample_repo checkout -f -B baseline refs/tags/baseline

git init sample_repos/buglens-demo-app
git -C sample_repos/buglens-demo-app fetch "$PWD/sample_repos/buglens-demo-app.bundle" \
  '+refs/heads/*:refs/remotes/fixture/*' '+refs/tags/*:refs/tags/*'
git -C sample_repos/buglens-demo-app checkout -f -B main refs/remotes/fixture/main
```

If you already have the repositories with their local `.git` history (as in the original
development workspace), skip this step. Verify the expected tags exist:

```bash
git -C sample_repo tag --list        # baseline, fixed
git -C sample_repos/buglens-demo-app tag --list   # buggy-baseline, fixed
```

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

With PostgreSQL available (for example `docker compose up -d postgres`), apply the migrations and
start the API:

```bash
cp .env.example .env
# Set SAMPLE_REPO_PATH to the fixture path when running outside Docker
python scripts/migrate.py
uvicorn backend.app.main:app --reload
```

The migrations are additive and idempotent; the backend Docker command runs them automatically
before starting Uvicorn. `scripts/migrate.py --check` reports pending migrations without creating
the migration ledger.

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
| `PATCH_AGENT_PROVIDER` | `heuristic` (offline, default) or `llm` | `heuristic` |
| `GITHUB_TOKEN` | Fine-grained token for draft PR creation | *(empty = draft PR disabled)* |
| `GITHUB_DEFAULT_REPO` | `OWNER/REPOSITORY` allowed to receive draft PRs | *(empty)* |
| `CORS_ALLOW_ORIGINS` | Comma-separated origins | `http://localhost:5173,http://localhost:8080` |
| `FRONTEND_PORT` | Host port for the dev frontend | `5173` |
| `INSTALL_ML` | Install the CPU-only ML extra for vector search | `false` |
| `EMBEDDING_MODEL` | Embedding model used for indexing/search | `sentence-transformers/all-MiniLM-L6-v2` |
| `SAMPLE_REPO_PATH` | Path to the BL-001 fixture inside the container | `/app/sample_repo` |
| `REPOSITORY_WORKSPACE_PATH` | Root for registered repository clones | `/app/data/repositories` |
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
- `docs/STAGE1_PLATFORM.md` — Stage 1 platform guide and demo flow
- `docs/REAL_FIX_AND_GITHUB_FLOW.md` — patch, verification and draft PR workflow
- `docs/api/API_CONTRACTS.md` — request/response contracts
- `docs/decisions/0006-demo-runtime.md` — demo architecture rationale
- `sample_repo/history.bundle` and `sample_repos/buglens-demo-app.bundle` — bundled fixture Git histories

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