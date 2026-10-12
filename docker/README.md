# docker/

Container definitions for local development and controlled test execution.

## Purpose

Provide reproducible builds and an isolated environment for running permitted tests.

## Suggested files (planned — not created yet)

| File | Purpose |
|---|---|
| `backend.Dockerfile` | Builds the FastAPI backend image (referenced by `docker-compose.yml`). |
| `frontend.Dockerfile` | Builds the Vite dev/build image (referenced by `docker-compose.yml`). |
| `sandbox.Dockerfile` | Minimal, network-restricted image used to run `pytest` on the sample repo. |
| `sandbox-entrypoint.sh` | Applies resource limits and runs the allow-listed test command. |

## Safety note

Local Docker is **convenience isolation**, not a security boundary for hostile code. Stronger
isolation (e.g. gVisor) is a documented future consideration, not a current claim.

## Rules

- No secrets baked into images; pass them at runtime via environment variables.
- The sandbox runs with restricted network and resource limits.

Owner: Member 2 (infrastructure lead); Member 4 collaborates on the sandbox.
