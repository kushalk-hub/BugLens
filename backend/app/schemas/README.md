# backend/app/schemas

Backend-only Pydantic models that are **not** part of the shared API contract.

Use this folder only for internal shapes (e.g. an internal task payload). Anything that crosses the
API boundary must live in `shared/api_contracts/` instead.

Rules:
- Prefer `shared/`. Do not duplicate a shared model here.
- If a model turns out to be shared, move it to `shared/` and update the docs.

Owner: Member 2.
