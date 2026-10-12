# retrieval/hybrid_search

The core search: semantic + keyword + fuzzy, merged with RRF.

Suggested files:
- `search.py` — `search_history(bug, top_k=5) -> list[HistoryMatch]`.
- `semantic.py` — pgvector top-k by cosine distance.
- `keyword.py` — `tsvector` full-text search (`plainto_tsquery`).
- `fuzzy.py` — `pg_trgm` similarity on title/error text.
- `rrf.py` — `rrf(lists, k=60)`.

Rules:
- Each method returns a ranked list of record ids; merge with RRF.
- Apply a minimum-score threshold so weak matches don't appear strong.
- Always attach source references; never present similarity as proof.
- An empty result is a valid, honest outcome.

Owner: Member 3.
