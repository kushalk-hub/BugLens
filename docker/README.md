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

The backend image installs only the core + `db` dependencies; the heavy `ml`
extra (torch / sentence-transformers) is excluded so the image stays small and
retrieval falls back to keyword/fuzzy search. `docker-compose.yml` bind-mounts
the source for live reload, but each image also runs standalone. `.dockerignore`
at the repository root keeps `.venv`, `node_modules`, datasets and secrets out of
the build context — no secrets are baked into either image.

## Safety note

Local Docker is **convenience isolation**, not a security boundary for hostile code. Stronger
isolation (e.g. gVisor) is a documented future consideration, not a current claim.

## Rules

- No secrets baked into images; pass them at runtime via environment variables.
- The sandbox runs with restricted network and resource limits.

Owner: Member 2 (infrastructure lead); Member 4 collaborates on the sandbox.
