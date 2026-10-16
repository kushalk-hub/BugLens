# docs/api

API documentation and the **contract rules** every member must follow.

## Contents

| File | What it is |
|---|---|
| [API_CONTRACTS.md](API_CONTRACTS.md) | Full request/response specs, validation rules, error model, examples |

Shared models live in [`../../shared/api_contracts/`](../../shared/api_contracts/).

## Shared-contract rule

> All members must agree on request and response structures **before** implementation.
> No member changes a field, endpoint, status value, or table name without updating the contract
> docs and telling the team.

## Planned endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/investigations` | Submit a bug report and start an investigation |
| `GET` | `/api/v1/investigations/{investigation_id}` | Retrieve investigation status and results |
| `GET` | `/api/v1/investigations/{investigation_id}/report` | Retrieve the structured investigation report |
| `POST` | `/api/v1/webhooks/jira` | Receive Jira webhook events |
| `POST` | `/api/v1/webhooks/github` | Receive GitHub webhook events |
| `POST` | `/api/v1/search` | Query historical evidence (hybrid vector + keyword + fuzzy) |
| `GET` | `/api/v1/health` | Check application health |

### Purpose of each endpoint

- **POST /investigations** — validate the bug, create the investigation, start the workflow, return an id.
- **GET /investigations/{id}** — the frontend polls this for step-by-step progress.
- **GET /investigations/{id}/report** — the evidence report once the investigation is complete.
- **POST /webhooks/jira** — ingest Jira events (signature-verified, duplicate-safe).
- **POST /webhooks/github** — ingest GitHub events (signature-verified, duplicate-safe).
- **POST /search** — search indexed history directly; returns results plus retrieval diagnostics.
- **GET /health** — liveness/readiness for the app and its dependencies.

> See `API_CONTRACTS.md` for the full specification, validation rules and error codes.
