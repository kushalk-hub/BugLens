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
    `reranker_mode`, `embedding_backend`, `embedded_documents`, `indexed_documents`, `warnings`,
    `failures`, `ok`, `as_dict()`.
  - `RetrievalMethod` / `StageStatus` — `OK` / `FAILED` / `SKIPPED`.
- `rca.py` — §6 root-cause retrieval: `search_root_causes(...)` / `search_root_causes_detailed(...)`
  default to the `RCA` + `CONFLUENCE` sources and can filter to documents that actually carry a
  `root_cause`/`resolution` (`structured_only=True`). RCA documents that only label their root cause
  in prose (`Root cause: …`, `Fix: …`) get those fields recovered into `metadata` at index time by
  `retrieval.indexing.enrichment.extract_rca_metadata`, so the filter still sees them.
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

Score semantics (important):
- The final `HistoryMatch.score` is a **normalised weighted-RRF rank score in `[0, 1]`**, not a
  probability and not a calibrated similarity. `1.0` means "ranked first in every participating
  retriever"; it says nothing about absolute correctness. Do not threshold or display it as if it
  were confidence.
- Retriever scores are only comparable *within* a retriever. In particular MiniLM cosine similarity
  is dense on this corpus (an off-topic query still reaches ~0.62), so there is deliberately **no
  absolute cosine floor**. Instead vector-only candidates are capped
  (`RETRIEVAL_VECTOR_CANDIDATE_LIMIT`, default 25) so the weak vector tail can't fill results.
- `pg_trgm` similarity *is* calibrated here, so fuzzy is gated absolutely
  (`RETRIEVAL_MIN_FUZZY_SIMILARITY`, default 0.28): labelled duplicates score >= ~0.32, unrelated
  documents <= ~0.27.
- `keyword.py` uses `plainto_tsquery`, which ANDs all query terms, so it is precision-oriented: a
  long natural-language query usually matches only its true source document.
- `embedding_backend` reflects the index, not just config: with embeddings enabled but no stored
  vectors it reports `tfidf-fallback (no stored vectors)` and adds a `failures` note, rather than
  advertising semantic search that cannot run.

Owner: Member 3.
