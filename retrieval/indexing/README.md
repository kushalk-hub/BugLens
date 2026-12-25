# retrieval/indexing

Loads and normalises historical documents into PostgreSQL.

Suggested files:
- `loader.py` — read sources, clean text, compute `content_hash`, upsert `indexed_documents`.
- `chunker.py` — split by section into `document_chunks` while keeping the whole-page link. A block
  that declares a heading (Markdown `#`/`##` or HTML `<h1>`–`<h6>`) always starts a new chunk and is
  recorded as that chunk's `heading`, so a hit can point at the named section.
- `enrichment.py` — fold comments/previous fixes into the body, and `extract_rca_metadata(body)` to
  recover structured RCA fields (`root_cause`, `resolution`, …) from labelled prose.

Rules:
- Preserve provenance (`source_url`, `external_id`).
- Mark generated data `synthetic = true`.
- Deduplicate by `(source_type, external_id)` and `content_hash`.
- `affected_files` must reference real files in `sample_repo/`.

Owner: Member 3.
