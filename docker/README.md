# docker/

Container definitions for local development and controlled test execution.

## Purpose

Provide reproducible builds and an isolated environment for running permitted tests.

## Files

| File | Purpose |
|---|---|
| `backend.Dockerfile` | FastAPI + retrieval + AI image (referenced by `docker-compose.yml`). |
| `frontend.Dockerfile` | Vite + React + TypeScript image (referenced by `docker-compose.yml`). |
| `sandbox.Dockerfile` | *(planned)* Minimal, network-restricted image used to run `pytest` on the sample repo. |
| `sandbox-entrypoint.sh` | *(planned)* Applies resource limits and runs the allow-listed test command. |

The backend image installs only the core + `db` dependencies; the heavy `ml` extra (torch / sentence-transformers) is excluded so the image stays small and retrieval falls back to keyword/fuzzy search. `docker-compose.yml` bind-mounts the source for live reload, but each image also runs standalone. `.dockerignore` at the repository root keeps `.venv`, `node_modules`, datasets and secrets out of the build context — no secrets are baked into either image.

## Quick Start

### Prerequisites

- Docker Desktop or Docker Engine installed
- Docker Compose available (v2+ recommended)
- A local copy of this repository

### Development Stack

For local development with live reload:

```bash
# From repository root
docker compose up -d --build
```

This starts:
- **Frontend** (Vite dev server): `http://localhost:5173`
- **Backend** (FastAPI with uvicorn reload): `http://localhost:8000`
- **PostgreSQL**: `localhost:5432` (internal only)

### Production-Style Stack

For a production-like setup with nginx-served frontend and same-origin API proxying:

```bash
# 1. Copy and configure environment
cp .env.example .env
# Edit .env with your settings

# 2. Start production stack
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

This starts:
- **PostgreSQL**: `localhost:5432`
- **Backend API**: `http://localhost:8000`
- **Frontend** (nginx): `http://localhost:8080`

### Verify Services

```bash
# Check container status
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps

# Backend health
curl http://localhost:8000/api/v1/health

# Frontend (open in browser)
open http://localhost:8080
```

### Stop and Clean Up

```bash
# Stop development stack
docker compose down

# Stop production stack
docker compose -f docker-compose.yml -f docker-compose.prod.yml down

# Stop and remove volumes (database data)
docker compose -f docker-compose.yml -f docker-compose.prod.yml down -v
```

## Configuration

### Environment Variables

Create `.env` from `.env.example` and configure:

| Variable | Description | Default |
|---|---|---|
| `POSTGRES_USER` | Database user | `buglens` |
| `POSTGRES_PASSWORD` | Database password | `buglens` |
| `POSTGRES_DB` | Database name | `buglens` |
| `LLM_PROVIDER` | LLM provider (`openrouter`, `heuristic`) | `heuristic` |
| `OPENROUTER_API_KEY` | API key for OpenRouter | *(required for LLM)* |
| `OPENROUTER_MODEL` | Model to use | `anthropic/claude-3.5-sonnet` |
| `CORS_ALLOW_ORIGINS` | Allowed CORS origins | `http://localhost:5173,http://localhost:8080` |
| `ENVIRONMENT` | Runtime environment | `development` |

### Docker Compose Files

- **`docker-compose.yml`**: Base development configuration with bind mounts for live reload
- **`docker-compose.prod.yml`**: Production override — nginx frontend, PostgreSQL, no bind mounts
- **`.env.example`**: Template for environment configuration

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Production Stack                         │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────┐    ┌──────────┐    ┌──────────┐               │
│  │ Frontend │    │ Backend  │    │PostgreSQL│               │
│  │ (nginx)  │◄───│ (FastAPI)│◄───│          │               │
│  │  :8080   │    │  :8000   │    │  :5432   │               │
│  └──────────┘    └──────────┘    └──────────┘               │
│       │              │                                       │
│       └──────────────┴────── /api proxy (nginx)             │
└─────────────────────────────────────────────────────────────┘
```

### Development vs Production

| Aspect | Development | Production-Style |
|---|---|---|
| Frontend | Vite dev server (HMR) | nginx static build |
| API Proxy | CORS | Same-origin `/api` via nginx |
| Source Mounts | Bind-mounted | Baked into image |
| Database | SQLite (optional) | PostgreSQL |
| Config | `.env` + defaults | `.env` required |

## Safety Notes

- **No secrets in images**: All secrets passed at runtime via environment variables
- **Local Docker is convenience isolation**, not a security boundary for hostile code
- **Sandbox** (planned): Network-restricted, resource-limited container for test execution
- Stronger isolation (e.g., gVisor) is a documented future consideration

## Troubleshooting

### Port Conflicts

If ports 5173, 8000, 8080, or 5432 are in use:

```bash
# Check what's using the port
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # macOS/Linux

# Or change ports in docker-compose.yml / docker-compose.prod.yml
```

### Database Connection Issues

```bash
# Check postgres logs
docker compose logs postgres

# Verify database is healthy
docker compose exec postgres pg_isready -U buglens
```

### Build Failures

```bash
# Clean rebuild
docker compose build --no-cache

# Remove all containers and volumes for fresh start
docker compose down -v
docker system prune -f
```

## Rules

- No secrets baked into images; pass them at runtime via environment variables
- The sandbox runs with restricted network and resource limits
- Use `.dockerignore` to exclude local artifacts from build context

## Owner

Member 2 (infrastructure lead); Member 4 collaborates on the sandbox.

## Related Documentation

- [Root README](../README.md) — Project overview and quick start
- [Architecture Decision: Demo Runtime](../docs/decisions/0006-demo-runtime.md)
- [Environment Configuration](../.env.example)