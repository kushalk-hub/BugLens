# backend/app/api

HTTP routing layer. Keep handlers thin: validate input, call a service, return a contract model.

Layout:
- `v1/health.py` — `GET /api/v1/health`.
- `v1/investigations.py` — `POST /investigations`, `GET /investigations/{id}`,
  `GET /investigations/{id}/report`.
- `v1/webhooks.py` — `POST /webhooks/jira`, `POST /webhooks/github`.

Rules:
- Responses use `shared/api_contracts` models.
- Errors raise `shared.errors.BugLensError`; a single handler renders the envelope.
- No business logic here — delegate to `app/services/`.

Owner: Member 2.
