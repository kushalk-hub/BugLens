# ADR-0006: Demo runtime (SQLite + TF-IDF, heuristic planner)

Status: **Accepted** (for the 4-person, 4-day demo)
Date: 2026-10-12

## Context

The demo must run on the developer laptop, which has **no Docker, no PostgreSQL, no Ollama**, and no
Python packages installed. Four team members must produce a working vertical slice in 4 days:
bug → historical search → code localisation → test run → evidence report.

The full product design (PostgreSQL 16 + pgvector + sentence-transformers + LangGraph + real LLM via
Docker Compose) is the **target architecture**. Installing it on this machine would consume most of
the 4-day budget before any demo logic exists, and adds failure modes (image downloads, pgvector
build, model downloads, API-key dependence).

## Decision

Ship the demo on a deliberately lighter runtime while keeping the same contracts, tables and enums:

| Area | Product (future) | Demo (this laptop) |
|---|---|---|
| Database | PostgreSQL 16 + pgvector + tsvector + pg_trgm | SQLite 3 + FTS5 (same tables/enums) |
| Retrieval | sentence-transformers semantic + keyword + fuzzy + RRF | FTS5 full-text + TF-IDF scoring + RRF (no embeddings) |
| AI planner | Real LLM (OpenRouter/Ollama) generates hypotheses | Deterministic heuristic planner by default; **real LLM via OpenRouter free tier** (`LLM_PROVIDER=openrouter` + key) with automatic heuristic fallback |
| Test execution | Docker sandbox | Subprocess with a strict pytest allow-list |
| Confluence | Real REST integration | Simulated pages loaded into the index (offline); real REST optional if credentials exist |

Every deviation is isolated behind the module interface defined in the module READMEs, so the
product stack can be swapped in without changing the contracts.

## Consequences

- **Pro:** Zero heavy installs; demo works offline 100% of the time; 4-day deadline realistic;
  same API/report so the demo still shows the real product pipeline.
- **Con:** No real semantic embeddings to demo; LLM reasoning only when an OpenRouter free-tier key
  is set (rate-limited to ~20 req/min, 50 req/day — ample for the demo); pgvector/tsvector SQL cannot
  be executed as written (SQLite-compatible DDL kept in sync).
- **Migration:** the OSS PostgreSQL `schema.sql` remains the authoritative schema; the SQLite demo
  schema is a thin adaptor and both must stay in sync via `database/` tests.