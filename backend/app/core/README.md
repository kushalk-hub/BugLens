# backend/app/core

Cross-cutting infrastructure for the backend.

Suggested files:
- `config.py` — settings from environment variables (`pydantic-settings`).
- `database.py` — connection pool and a `ping()` health probe.
- `logging.py` — structured logging with secret redaction.
- `state.py` — `InvestigationState`, step tracking, and status transitions.

Rules:
- No feature/business logic.
- Never log secrets or raw tokens.

Owner: Member 2.
