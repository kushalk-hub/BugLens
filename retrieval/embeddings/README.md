# retrieval/embeddings

Turns text into vectors for semantic search.

Suggested files:
- `embed.py` — `embed_texts(list[str])` and `embed_query(str)`, using sentence-transformers.
- `model.py` — lazy model loading + local cache (works offline after first download).

Rules:
- One embedding model (`EMBEDDING_MODEL`, dim 384) shared by indexing and querying.
- Cache the model; never re-download per request.
- Keep embedding calls local (no per-request API cost).

Owner: Member 3.
