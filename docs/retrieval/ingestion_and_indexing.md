# Ingestion and indexing

This document describes how documents get into PostgreSQL, what provenance each
row carries, and how to re-run an ingestion safely.

## Document contract

Every indexed document has three independent labels:

| Column | Answers | Values |
| --- | --- | --- |
| `source_type` | Where did it come from? | `MANUAL`, `JIRA`, `GITHUB_ISSUE`, `GITHUB_PR`, `CONFLUENCE`, `RCA`, `SYNTHETIC`, `BUGZILLA` |
| `document_type` | What is it? | `BUG`, `ISSUE`, `COMMENT`, `LOG`, `RESOLUTION_REPORT`, `CONFLUENCE`, `RCA`, `PR`, `MANUAL` |
| `data_origin` | Is it generated or recorded? | `synthetic`, `real` |

`synthetic` (boolean) is kept for older callers and always agrees with
`data_origin`. The loader sets all three together in
`retrieval/indexing/loader.py::normalize`, which is the only place that
decides them.

External identifiers are namespaced per corpus so they can never collide:

| Corpus | `external_id` |
| --- | --- |
| Synthetic bundle | bundle ids (`BUG-0001`, `CONF-0001`, …) |
| Mozilla archive | `MOZ-<row index>` |
| Bugzilla sample | `MOZBUG-<Issue_id>` |

## Corpora

### Synthetic bundle

`buglens_synthetic_retrieval_csv/buglens_synthetic_csv/` holds 4,278 searchable
records across six document types (500 bugs, 1,500 comments, 1,003 logs, 275
resolutions, 500 Confluence pages, 500 RCAs).

Two files are **not** documents:

* `bug_investigations.csv` is written to the canonical
  `synthetic_bug_investigations` table only.
* `searchable_documents.csv` is the verification artifact. Its ids must equal
  the ids that were indexed; it is never read as a source.

Confluence pages and RCAs are rendered to long form at ingest
(`retrieval/synthetic/render.py`) because the bundle's raw text is short. The
effect is visible in the index: the 500 Confluence documents average ~12.4k
characters and the 500 RCAs ~7.7k characters, versus ~1.5k for a bug.

The bundle is generated demo data. It is always `data_origin='synthetic'` and
must never be presented as real history.

### Mozilla archive

Source: `data/processed/issues.csv`. The file was assembled by joining fields
by hand, so a body containing a double quote closes the quoted body field
early. A CSV reader therefore sees 49,715 rows of which 16,966 are fragments of
a real body, and 367 documents keep only the first part of their body.

`scripts/repair_archive_csv.py` re-reads the file as **record blocks** (a record
starts at a line beginning with a known source type and owns every physical
line up to the next one), which recovers the complete body and emits a properly
quoted CSV:

```bash
python scripts/repair_archive_csv.py \
  --in data/processed/issues.csv \
  --out data/processed/issues_repaired.csv
```

Result: 32,749 records (32,426 JIRA, 323 GITHUB_ISSUE), all with a title and a
body, all `data_origin='real'`, all 35 `data/duplicate_pairs.yaml` identifiers
present. The original file is never modified. The repair is idempotent.

The archive is mislabelled as JIRA in the source column; it is real Mozilla
Bugzilla history. Provenance is recorded as the source file states it, with
`data_origin='real'`, and the mismatch is documented rather than silently
rewritten.

### Bugzilla sample

`train.csv` is sampled deterministically with seed 42 so a re-run indexes the
same bugs. `test.csv` is the held-out evaluation split and is deliberately not
readable by the ingestion script.

```bash
python scripts/ingest_bugzilla_csv.py --limit 5000 --seed 42 --batch-size 500
```

## Writing rows

Two paths share the same embedding and chunking code:

* `retrieval/indexing/loader.py::load_documents` — per document. Correct for
  small seed files; one statement per chunk.
* `retrieval/indexing/bulk_ingest.py::bulk_ingest` — batched. One document
  upsert per document (it must return the id), one `DELETE` for the batch's old
  chunks, one `executemany` for the new chunks, all inside a per-document
  savepoint so one bad row does not abort the batch.

Large corpora must use the bulk path:

```bash
python scripts/load_seeds.py \
  --seed data/processed/issues_repaired.csv \
  --bulk --batch-size 2000
```

### Chunking

`retrieval/indexing/chunker.py` splits a document into ~800-character chunks on
heading/paragraph boundaries with overlap, and stores for each chunk: content,
heading, content hash, `document_type`, `data_origin` and
`parent_external_id`. Provenance is copied onto the chunk because a chunk is
only usable as evidence if you can still say which document it came from.

### Embedding

* Model: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, normalised).
* Document vector text: `f"{title}\n{body}"`.
* Chunk vector text: the chunk content only.
* Query text: the raw query.

The model is loaded once per process (`lru_cache`); the first query in a cold
process pays a ~25 s load, later queries ~15 ms.

## Statuses: never falsely successful

A missing vector is never written as `EMBEDDED`:

| Situation | `embedding_status` |
| --- | --- |
| Vector produced | `EMBEDDED` |
| Embedding run failed, an older vector is kept | `STALE` |
| Embedding run failed, no vector exists | `FAILED` |
| Embedding intentionally skipped | `SKIPPED` |
| No embedding was requested | `NOT_REQUESTED` |

The same rule applies per chunk: `replace_chunks(..., fallback_status=...)`
records the run's status on a chunk that has no vector instead of inheriting
`EMBEDDED` from its neighbours.

## Idempotency and resumability

`bulk_ingest` computes a content hash and compares it with the stored state.
A document whose text, model and chunk count are unchanged is skipped
(`documents_skipped`), so re-running an interrupted ingestion resumes where it
stopped instead of re-embedding everything. `--reembed` (via `force_reembed`)
overrides the skip.

This matters in practice: a full archive ingestion can run for over an hour, and
a re-run must be cheap and safe.

## Verifying an ingestion

```sql
SELECT source_type, data_origin, count(*) FROM indexed_documents GROUP BY 1, 2;
SELECT embedding_status, count(*) FROM indexed_documents GROUP BY 1;
SELECT count(*) FROM indexed_documents WHERE embedding IS NULL;
SELECT count(*) FROM document_chunks WHERE embedding IS NULL;
```

After a large load, rebuild the approximate vector indexes so they reflect the
new row distribution:

```sql
REINDEX INDEX idx_documents_embedding;
REINDEX INDEX idx_chunks_embedding;
```

## Performance indexes

Migration `0006_retrieval_performance_indexes.sql` adds:

* `idx_documents_body_prefix_trgm` — GIN trigram index on `left(body, 2000)`,
  the expression the fuzzy stage filters on.
* `idx_chunks_content_trgm` — GIN trigram index on chunk content.

Without the first index, every fuzzy search scored the trigrams of every
document (3.7 s per query at 31k documents).
