# retrieval/hybrid_search

The core search: semantic + keyword + fuzzy, merged with weighted RRF and
optionally reranked. Every retriever is source-aware and skips soft-deleted rows
(`indexing_status = 'DELETED'`).

Files:
- `search.py` — the pipeline.
  - `search_history(query, top_k=None, conn=None, *, investigation_id=None, sources=None) -> list[HistoryMatch]`
  - `search_history_detailed(...) -> RetrievalOutcome` (same inputs; adds per-stage status)
  - `source_availability(conn, sources) -> dict[str, bool]` / `_source_counts(...)`
  - `RetrievalOutcome` — `matches`, `stages`, `sources_searched`, `sources_unavailable`,
    `reranker_mode`, `embedding_backend`, `failures`, `ok`, `as_dict()`.
  - `RetrievalMethod` / `StageStatus` — `OK` / `FAILED` / `SKIPPED`.
- `rca.py` — §6 root-cause retrieval: `search_root_causes(...)` / `search_root_causes_detailed(...)`
  default to the `RCA` + `CONFLUENCE` sources and can filter to documents that actually carry a
  `root_cause`/`resolution` (`structured_only=True`).
- `semantic.py` — pgvector top-k by cosine distance, plus `search_semantic_with_sections()` which
  also matches stored chunk embeddings and returns the best section heading per document.
- `keyword.py` — `tsvector` full-text search (`plainto_tsquery`).
- `fuzzy.py` — `pg_trgm` similarity on title/error text.
- `filters.py` — `normalize_sources()` (case-insensitive, drops unknown keys) and
  `source_filter_clause()` used by every retriever.
- `rrf.py` — `rrf(rankings, k=60, weights=None)`, `max_rrf_score(...)`, `normalize_scores(...)`.

Rules:
- Each method returns a ranked list of `(record_id, score)`; merge with weighted RRF.
- Apply a minimum-score threshold so weak matches don't appear strong.
- A failing stage is reported (`FAILED` + `failures`), never silently dropped, and never breaks the
  other stages; `ok` is `False` when any stage failed.
- Reranking is optional and reports its real mode (`cross_encoder`, `lexical_fallback`, `disabled`,
  `unavailable`, `not_applicable`) — a fallback is never labelled as a cross-encoder.
- Always attach source references; never present similarity as proof.
- An empty result is a valid, honest outcome.

Owner: Member 3.
