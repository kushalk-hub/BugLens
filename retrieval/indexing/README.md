# retrieval/indexing

Loads and normalises historical documents into PostgreSQL.

Suggested files:
- `loader.py` — read sources, clean text, compute `content_hash`, upsert `indexed_documents`.
- `chunker.py` — split by section into `document_chunks` while keeping the whole-page link.

Rules:
- Preserve provenance (`source_url`, `external_id`).
- Mark generated data `synthetic = true`.
- Deduplicate by `(source_type, external_id)` and `content_hash`.
- `affected_files` must reference real files in `sample_repo/`.

Owner: Member 3.
