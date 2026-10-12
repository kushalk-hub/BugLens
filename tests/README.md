# tests/ (top-level)

Cross-module and end-to-end tests that exercise the whole pipeline.

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder validates the whole pipeline across all of them.
Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 4):** the end-to-end demo tests that prove Workstreams 1–4 connect
(submit → retrieve → localise → report). Everyone contributes cases; Member 4 owns the harness.

## Purpose

Module folders have their own unit tests. This folder is for tests that cross boundaries: backend
API + retrieval + code intelligence + AI + report, verified together.

## Suggested files

| File | Purpose |
|---|---|
| `test_end_to_end.py` | Submit a bug → poll → fetch report, using fakes for external services. |
| `test_scenarios.py` | The three scenarios: match found, no match, insufficient evidence. |
| `conftest.py` | Shared fixtures (fake repo, fake LLM, seeded DB). |

## Rules

- Prefer fakes/stubs over real network and real LLMs.
- Every test asserts on **real** returned data, never fabricated output.
- Document any test that requires a live database.

Run: `pytest tests -q`.

Owner: Member 4 (Code Intelligence & Testing) coordinates; everyone contributes.
