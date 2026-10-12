# backend/app/dependencies

FastAPI dependency providers (function-based dependencies).

Suggested files:
- `settings.py` — `get_settings()`.
- `database.py` — `get_db()` session/pool provider.
- `webhooks.py` — signature verification dependency for Jira/GitHub.

Rules:
- Providers are pure wiring; no business logic.
- Keep them easy to override in tests.

Owner: Member 2.
