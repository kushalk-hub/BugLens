# retrieval/reranking

Optional second-stage reranker over the top-k candidates.

Suggested files:
- `cross_encoder.py` — rescore candidates with a cross-encoder when `RERANKER_ENABLED=true`.

Rules:
- Disabled by default; the MVP works without it.
- Never let reranking turn "no match" into a confident match.

Owner: Member 3.
