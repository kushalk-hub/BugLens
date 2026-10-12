# shared/api_contracts

The Pydantic models that define every API request and response.

Files:
- `models.py` — all request/response models.
- `__init__.py` — public re-exports (`from shared.api_contracts import ReportResponse`).

Suggested additions:
- `validators.py` — shared validators reused across models.

Rules:
- Framework-agnostic (no FastAPI imports).
- Keep in lockstep with `docs/api/API_CONTRACTS.md` and `frontend/src/types/`.

Owned by: all members (change requires team notice).
