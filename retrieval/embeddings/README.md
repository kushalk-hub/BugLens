# retrieval/embeddings

Turns text into vectors for semantic search.

Suggested files:
- `embed.py` — `embed_texts(list[str])` and `embed_query(str)`, using sentence-transformers.
- `model.py` — lazy model loading + local cache (works offline after first download).
- `pipeline.py` — batched embedding + dimension validation.
- `reindex.py` — DB-wide resumable (re-)embedding. Also repairs documents whose **chunks** are still
  missing vectors (`documents_needing_embedding(..., include_missing_chunks=True)`), so a partial
  chunk-embedding failure is healed by re-running `scripts/reindex_embeddings.py`.

Rules:
- One embedding model (`EMBEDDING_MODEL`, dim 384) shared by indexing and querying.
- Cache the model; never re-download per request.
- Keep embedding calls local (no per-request API cost).

Owner: Member 3.
