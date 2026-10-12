# retrieval/tests

Tests for embeddings, indexing, hybrid search, and webhooks.

Suggested files:
- `test_search.py` — true match ranks top-k; no-match returns `[]`; provenance present.
- `test_rrf.py` — RRF merge ordering.
- `test_webhooks.py` — signature rejection + duplicate detection.
- `test_indexing.py` — content hashing and dedupe.

Run: `pytest retrieval/tests -q`.

Owner: Member 3.
