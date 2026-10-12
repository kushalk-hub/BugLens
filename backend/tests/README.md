# backend/tests

Tests for the API and coordination services. Use FastAPI's test client with dependencies overridden
by fakes/stubs from other modules.

Suggested files:
- `test_health.py` — `/api/v1/health` returns `200`.
- `test_investigations.py` — create → get → report happy path; `404`, `409` cases.
- `test_webhooks.py` — signature reject, duplicate detection.

Run: `pytest backend/tests -q`.

Owner: Member 2.
