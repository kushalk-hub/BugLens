# ADR-0007: Retrieval uses PostgreSQL + pgvector with local sentence-transformers

Status: **Accepted**
Date: 2026-10-13
Supersedes (retrieval only): [ADR-0006](0006-demo-runtime.md)

## Context

ADR-0006 chose a demo runtime of SQLite + FTS5 + in-process TF-IDF for retrieval, because the target
laptop had no Docker or PostgreSQL and the 4-day budget could not absorb heavy installs.

That assumption no longer holds for Workstream 2 (Data & Retrieval):

- Docker Desktop and WSL2 are installed and working on the development machine.
- PostgreSQL 16 with the `pgvector` and `pg_trgm` extensions is running via `docker-compose.yml`.
- The `db` and `ml` Python extras (`psycopg`, `pgvector`, `sentence-transformers`, `numpy`) are
  installed in `.venv`, and the `all-MiniLM-L6-v2` model downloads and loads locally.

SQLite + TF-IDF also cannot demonstrate the retrieval quality the product needs: it has no real
semantic similarity, no vector index, and no trigram fuzzy matching.

## Decision

Ship retrieval on the **product** stack now, while keeping the frozen contracts unchanged:

| Area | Decision |
|---|---|
| Database | PostgreSQL 16 + `vector(384)` (pgvector) + `tsvector` + `pg_trgm`; schema in `database/schema.sql` |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (dim 384) run **locally** (no per-request API cost) |
| Search | Hybrid: pgvector cosine (semantic) + `ts_rank` (keyword) + `pg_trgm` similarity (fuzzy), merged with RRF (k=60) |
| Fallback | If embeddings are disabled/unavailable, semantic falls back to a deterministic TF-IDF scorer so retrieval still runs offline |
| Reranking | Optional cross-encoder, **off by default** (`RERANKER_ENABLED=false`) |
| Interface | Unchanged: `retrieval.hybrid_search.search.search_history(query, top_k) -> list[HistoryMatch]` |

This record supersedes ADR-0006 **only for retrieval** (database + search). The rest of ADR-0006
(heuristic/LLM planner, subprocess test execution, simulated Confluence pages) stands until separately
superseded.

## Consequences

- **Pro:** Real semantic retrieval is demonstrated end-to-end; the schema no longer needs a SQLite
  adaptor for retrieval; provenance (`source_url`, `score`, `snippet`, `synthetic`, `affected_files`)
  is preserved on every result.
- **Pro:** Embeddings run locally, so there is no API key, rate limit or network dependency in the
  search path.
- **Con:** the demo now requires Docker to be running for DB-backed retrieval. Keyword and fuzzy
  search require PostgreSQL; only the TF-IDF fallback works without a DB, and it needs seeded data in
  memory. Tests that need the DB skip cleanly when it is unavailable.
- **Con:** first run downloads the model (~90 MB) into the HuggingFace cache; the model is loaded once
  per process and cached.
- **Migration:** `database/schema.sql` is the single authoritative schema; `indexed_documents`,
  `document_chunks`, `source_references` and `webhook_events` are populated by `retrieval/`.
  Seed corpus lives in `database/seeds/seed_documents.json` (loaded by `scripts/load_seeds.py`); all
  seeded rows are `synthetic = true`.
