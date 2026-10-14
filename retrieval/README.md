# retrieval/ — Database, hybrid search & integrations

Status: **Implemented** (ADR-0007). See [docs/decisions/0007-embeddings-pgvector.md](../docs/decisions/0007-embeddings-pgvector.md).

> **Runtime (ADR-0007):** retrieval runs on **PostgreSQL 16 + pgvector + tsvector + pg_trgm** with
> **local sentence-transformers** (`all-MiniLM-L6-v2`, dim 384) and RRF fusion (k=60). If embeddings
> are disabled/unavailable, semantic search falls back to a deterministic in-process TF-IDF scorer.
> This supersedes ADR-0006 **for retrieval only**. Seed corpus = synthetic RCAs + simulated
> Confluence pages, all tagged `synthetic = true`; real Jira/Confluence/GitHub integrations are
> optional and used only when credentials are configured.

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder is the primary home for the one(s) marked for
Member 3. Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 3):** **Workstream 2** end-to-end — schema (pgvector / tsvector / pg_trgm),
embeddings, indexing, and hybrid search with RRF. You also supply the data access used by Workstream 1
and the `affected_files` hints consumed by Workstream 3.

## A. Purpose

Finds the most relevant **historical evidence** for a bug and normalises it with source references.
It owns the PostgreSQL data layer (with `database/`), embeddings, hybrid search (semantic + keyword +
fuzzy) with Reciprocal Rank Fusion, and the Jira / Confluence / GitHub integrations and webhooks.

## B. Responsibilities

- Embedding generation for documents and queries.
- Indexing/normalising historical documents (Jira issues, RCA/Confluence pages, PRs, commits).
- Hybrid search and RRF merge; optional cross-encoder reranking.
- Return ranked `HistoryMatch` records **with source references**.
- Jira, Confluence, and GitHub integrations (REST) and webhook ingestion.
- Webhook signature validation and duplicate-safe processing.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `embeddings/` | Text → vector (sentence-transformers), model loading/caching. |
| `indexing/` | Normalise and load documents/chunks into PostgreSQL; content hashing. |
| `hybrid_search/` | Semantic + keyword + fuzzy search, RRF merge, result formatting. |
| `reranking/` | Optional cross-encoder reranker applied to top-k candidates. |
| `integrations/jira/` | Jira REST client and payload normalisation. |
| `integrations/confluence/` | Confluence retrieval (exported pages first; REST later). |
| `integrations/github/` | GitHub issues/PRs/commits client. |
| `webhooks/` | Signature verification and duplicate-safe event handling. |
| `tests/` | Retrieval and integration tests. |

## D. Files to create

| Suggested file | Contains |
|---|---|
| `embeddings/embed.py` | `embed_texts(...)`, `embed_query(...)`; model cache. |
| `indexing/loader.py` | Load/normalise documents; compute `content_hash`; upsert. |
| `indexing/chunker.py` | Section-level chunking that preserves the whole-page link. |
| `hybrid_search/search.py` | `search_history(bug, top_k=5) -> list[HistoryMatch]`. |
| `hybrid_search/rrf.py` | `rrf(lists, k=60) -> dict[str, float]`. |
| `reranking/cross_encoder.py` | Optional reranker used only if enabled. |
| `integrations/jira/client.py` | Jira REST calls + normalisation. |
| `integrations/confluence/loader.py` | Load exported pages (safe path) then REST (later). |
| `integrations/github/client.py` | GitHub REST calls + normalisation. |
| `webhooks/verify.py` | HMAC signature verification (Jira/GitHub). |
| `tests/test_search.py`, `tests/test_webhooks.py` | Tests. |

## E. Inputs

- Bug title/description (query text) and optional repository context.
- Historical documents from seeds and integrations.
- Raw webhook payloads + signature headers (untrusted).

## F. Outputs

- `list[HistoryMatch]` (may legitimately be empty), each with `source_url`, `score`, `snippet`,
  `synthetic`, and `affected_files`.
- Persisted `indexed_documents`, `document_chunks`, `source_references`, `webhook_events` rows.

## G. Module interfaces

- **Exposes:** `retrieval.hybrid_search.search.search_history(bug, top_k) -> list[HistoryMatch]`.
- **Consumes:** `shared/api_contracts.models.HistoryMatch`, the shared enums, and the DB schema.
- **Consumed by:** the backend/`ai/` workflow (for context) — as supporting evidence only, never as
  proof of a root cause.

## H. Dependencies

- Runtime (product): sentence-transformers, `psycopg`, `httpx`, optional cross-encoder.
- Runtime (demo, ADR-0006): Python stdlib + `sqlite3` (FTS5) + TF-IDF scoring; `httpx` only for
  optional real integrations.
- Data (product): PostgreSQL + pgvector + tsvector + pg_trgm (schema in `database/`).
- Data (demo): SQLite + FTS5 mirroring the same tables/enums.
- Env: `EMBEDDING_MODEL`, `RETRIEVAL_TOP_K`, `RRF_K`, `RETRIEVAL_MIN_SCORE`, `JIRA_*`, `CONFLUENCE_*`,
  `GITHUB_*`.

## I. Testing responsibilities

- A bug with a true historical match ranks it in the top-k.
- A bug with no match returns `[]` (or only low-score items).
- Every result has a `source_url`, a score, and `synthetic=True` for generated data.
- Webhook: bad signature → rejected; duplicate delivery → deduped.
- Never crash on empty input or a DB error (raise a clear, typed error).

## J. Do not implement here

- No HTTP routes or report rendering (that is `backend/`).
- No code parsing or test execution (that is `code_intelligence/`).
- No LLM prompt/plan logic (that is `ai/`).
- No verdict decisions.

## K. Team ownership

- **Primary owner:** Member 3 (Retrieval, Database & Integrations).
- **Collaborators:** Member 2 (contract/enum changes), Member 4 (`affected_files` must match real
  repo paths), Member 1 (report rendering of matches).
