# retrieval/integrations/confluence

Confluence RCA/troubleshooting document retrieval.

Files:
- `client.py` — Confluence Cloud REST client: `ConfluenceClient` (basic auth, exponential backoff on
  `429`/`5xx` capped at 30s, fail-fast on other `4xx`, follows `_links.next`),
  `build_cql(spaces=, cql=, since=, extra=)`, `page_to_document(page, base_url=, synthetic=)`.
  Storage-format HTML is flattened to text (headings become Markdown so section chunking can name
  them) by `_storage_to_text`.
- `loader.py` — `load_exported_pages(path)` loads pages from a JSON export (the credential-free path).
- `sync.py` — `sync_confluence(conn, *, spaces, cql, since, limit, full, prune, store_chunks,
  force_reembed, embed, client)`: fetch → `load_documents` (stats merge) → optional prune of pages
  that disappeared from a full sync → commit. `sync_confluence_exported(conn, path, ...)` indexes an
  offline export through the same `load_documents` path (no credentials).
- `scripts/sync_confluence.py` — CLI wrapper (`--spaces --cql --since --full --prune --limit
  --exported --no-embed --chunks --reembed --json`); exits non-zero when the sync reported errors.

Rules:
- The safe path (exported files) is preferred for the MVP; no credentials required — those pages are
  **synthetic** (`synthetic=True`) and the report labels them as demo data. A ready sample lives at
  `database/seeds/confluence_export_sample.json`; index it offline with
  `python scripts/sync_confluence.py --exported database/seeds/confluence_export_sample.json --chunks`.
- Pages fetched over REST are real (`synthetic=False`) and carry the Confluence `space_key`, version
  number/date in `metadata`, labels, ancestors, and `source_modified_at`.
- Sync is incremental by default (`--since`); pruning only happens on a `--full` sync, so a partial
  run can never delete live documents.
- Keep the page URL as provenance; a missing credential pair is an error, never a silent no-op.

Owner: Member 3.
