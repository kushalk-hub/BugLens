# BugLens retrieval implementation — current state

## CURRENT STATE (updated 2026-10-22)

The retrieval implementation is substantially complete. PostgreSQL 16 + pgvector is running in Docker, migrations `0001`–`0006` are applied, and the corpus has been ingested with embeddings.

| Item | Status | Detail |
| --- | --- | --- |
| Docker / PostgreSQL / pgvector | Done | `buglens-postgres` healthy (PostgreSQL 16.15, pgvector 0.8.7); `buglens-backend` was observed restarting (logs not checked) |
| Migrations `0001`–`0006` | Done | Applied via `scripts/migrate.py`; `schema.sql` mirrored |
| Phase A–G code | Done | Provenance taxonomy, bulk ingest, chunker, filters, RRF by method, explanations, evaluator |
| Runtime corpus (ingested) | In progress | JIRA archive 28,000/32,749 (load resuming), BUGZILLA 5,000 done, SYNTHETIC 4,278 done |
| Chunks | ~121k (before full archive) | All indexed chunks embedded |
| Embeddings verified | Done | `vector_dims=384`, cosine self-distance 0, no zero vectors, ivfflat indexes present; REINDEX needed after full archive load |
| Phase H evaluation | In progress | Harness written; bundle + real proxy ran earlier on partial corpus (same-component proxy 15.75%); full archive-pairs eval blocked until load completes |
| Phase I tests / docs | In progress | 11 new guardrail tests pass; architecture.md + ingestion_and_indexing.md written; full pytest + frontend build pending post-load |

The original Phase-0 audit (below) is superseded by this section. It correctly described the missing ingestion/loader/provenance pieces, all of which have since been implemented: `scripts/load_seeds.py --bulk`, `scripts/repair_provenance.py`, `scripts/repair_archive_csv.py`, `retrieval/indexing/bulk_ingest.py`, `retrieval/hybrid_search/filters.py`, `retrieval/hybrid_search/rrf.py`, `retrieval/evaluation/{metrics,datasets}.py`, `scripts/evaluate_retrieval.py`, `retrieval/synthetic/render.py`, plus migration `0006` (retrieval performance indexes) and provenance columns mirrored into `schema.sql`.

---

**Original Phase-0 audit** (superseded; kept for reference):

**Audit date:** 2026-10-21  
**Scope:** backend, PostgreSQL/retrieval, supplied synthetic CSV bundle, embeddings, and monitoring.  
**Phase:** 0 only. No functional code or database changes were made.

## Executive summary

BugLens already contains a PostgreSQL 16 + pgvector retrieval implementation. Search combines vector, PostgreSQL full-text, and `pg_trgm` fuzzy retrieval with reciprocal-rank fusion; section chunks retain a foreign key to their indexed document; locally configured sentence-transformers embeddings are dimensioned at 384; reindexing and seed-loading commands exist.

The supplied normalized synthetic CSV bundle is **not currently importable by the existing seed loader without a mapping/ingestion layer**. The loader expects a flat `source_type, external_id, title, body, source_url, affected_files, synthetic` shape. The supplied `searchable_documents.csv` instead has `document_id, related_bug_id, title, content, document_type, source, source_url, data_origin, verification_status`, and the other CSVs contain relational bug/comment/log/investigation/resolution fields. The current indexer stores flat `indexed_documents` and chunks, but does not persist those normalized records as canonical relational records.

Monitoring is also incomplete for the stated target: `/api/v1/metrics` is an application-level JSON aggregate, not a Prometheus exposition endpoint. There is no `/ready` route, Prometheus service/config, or Grafana configuration in the inspected repository. Docker Compose configuration parses, but the Docker daemon is unavailable in this environment, so live PostgreSQL, indexing, and scrape behavior could not be checked.

## Repository map and observed behavior

| Area | Existing implementation |
|---|---|
| API and request flow | `backend/app/api/v1/search.py` calls `backend/app/services/search_service.py`, which calls `retrieval.hybrid_search.search.search_history_detailed`. Investigation requests enter through `backend/app/api/v1/investigations.py`; the evidence adapter in `backend/app/services/evidence_service.py` forms a query from title, description, repro steps, and stack trace, then invokes the same detailed hybrid search. |
| Search | `retrieval/hybrid_search/search.py` runs semantic, keyword, and fuzzy stages, fuses rankings with RRF, optionally reranks, and returns source-aware matches and diagnostics. Semantic search uses stored pgvector vectors when available and TF-IDF fallback otherwise. |
| Storage | `database/schema.sql` creates PostgreSQL extensions `vector` and `pg_trgm`; `indexed_documents` stores source type, external ID, title/body, URL, synthetic flag, content hash, JSON metadata, indexing/embedding status, model, dimension, and vector. `document_chunks` references its indexed document, stores ordered chunks and vectors, and has a unique `(document_id, chunk_index)` constraint. |
| Migrations | `scripts/migrate.py` applies the authoritative schema to a fresh database and numbered migrations to an existing one. Migrations are recorded in `schema_migrations`; the schema and migration conventions are documented in `database/migrations/README.md`. |
| Seed ingestion | `scripts/load_seeds.py` delegates JSON/CSV loading to `retrieval/indexing/loader.py`. Loading is idempotent by `(source_type, external_id)` and content hash; the loader reports inserted/updated/skipped/failed rows, chunks, embeddings, and errors. |
| Chunking and embeddings | `retrieval/indexing/chunker.py` splits documents into section-aware chunks. `retrieval/embeddings/pipeline.py` batches local embedding generation, retries failures, checks vector dimensions, and reports failures. The configured model is `sentence-transformers/all-MiniLM-L6-v2`, dimension 384. `scripts/reindex_embeddings.py` supports dry-run, limit, force, chunk options, and non-zero status on failures. |
| Retrieval provenance | Matches preserve source type, external ID, source URL, synthetic status, affected files, and RCA root-cause/resolution metadata. Detailed outcomes include retriever status, source availability, backend, and embedding coverage; investigation retrieval diagnostics are persisted. |
| Health and metrics | `backend/app/main.py` exposes root `/health`; `backend/app/api/v1/health.py` exposes `/api/v1/health`. Health reports process/database and LLM configuration status. `/api/v1/metrics` returns aggregate investigation/test statistics from the backend repository; it is not Prometheus format. No `/ready` endpoint or Prometheus instrumentation was found in the inspected backend/configuration. |
| Compose behavior | `docker-compose.yml` starts PostgreSQL, backend, and frontend. PostgreSQL runs `database/schema.sql` only when initializing an empty volume; the backend runs migrations before serving. Seed loading is an explicit command and is not run by `docker compose up`. No Prometheus/Grafana service or monitoring configuration was found. |

### Relevant files inspected

- `README.md`, `.env.example`, `pyproject.toml`, `docker-compose.yml`, `.gitignore`
- `database/schema.sql`, `database/migrations/README.md`, migrations `0003_searchable_document_model.sql` and `0004_investigation_retrieval.sql`
- `retrieval/config.py`, `retrieval/db.py`, `retrieval/models.py`, `retrieval/service.py`
- `retrieval/indexing/loader.py`, `retrieval/indexing/chunker.py`, `retrieval/ingest/stats.py`
- `retrieval/embeddings/embed.py`, `retrieval/embeddings/pipeline.py`, `retrieval/hybrid_search/search.py`, `retrieval/hybrid_search/semantic.py`
- `backend/app/main.py`, `backend/app/api/v1/{health,metrics,search,investigations}.py`, `backend/app/services/{search_service,evidence_service,metrics_service}.py`
- `scripts/{load_seeds,migrate,reindex_embeddings,evaluate_retrieval}.py`
- Supplied `buglens_synthetic_retrieval_csv/buglens_synthetic_csv/README.md` and all CSV files

No `AGENTS.md` was found at the repository root. The `.gitignore` contains an `AGENTS.md` ignore rule, so this finding is limited to the visible root-level lookup.

## Supplied synthetic CSV bundle

Counts and headers were read from the actual CSV files. A local consistency check found zero orphan bug references for comments, logs, knowledge documents, investigations, resolutions, and denormalized searchable documents. The `document_id` columns checked in RCA, Confluence, and searchable-document CSVs had no duplicate IDs.

| File | Rows | Actual purpose/shape |
|---|---:|---|
| `bugs.csv` | 500 | Canonical synthetic bug attributes, including issue key, title/description, priority, labels, environment, errors, status, timestamps, `source`, and `data_origin`. |
| `bug_comments.csv` | 1,500 | Comments linked by `bug_id`; includes author, content, timestamp, source, and origin. |
| `bug_logs.csv` | 1,003 | Logs linked by `bug_id`; includes severity, service, message, stack trace, request ID, environment, source, and origin. |
| `rca_documents.csv` | 500 | Linked RCA knowledge documents, including `verification_status`. |
| `confluence_documents.csv` | 500 | Local synthetic Confluence-style knowledge pages; these are not live Confluence exports. |
| `bug_investigations.csv` | 500 | Investigation summaries, candidate root causes, proposed fixes, evidence IDs, and status. |
| `bug_resolutions.csv` | 275 | Synthetic resolution examples; all rows in this snapshot are marked `VERIFIED` and developer-approved. These are fixture claims, not production-verified evidence. |
| `searchable_documents.csv` | 4,278 | Denormalized retrieval records; intended to be built from or indexed alongside canonical records, not ingested in addition to them without deduplication. |
| `retrieval_evaluation.csv` | 100 | Query/expected bug/document labels; both expected bug and expected document IDs are populated in this snapshot. |

All rows inspected carry `data_origin=synthetic`. The bundle README says its source URIs use `synthetic://` and explicitly states no live Jira or Confluence integration is used. The loader currently maps a different flat shape: it reads `source_type`, `external_id`, and `body`, expects a `synthetic` boolean, and does not map `data_origin`, `document_type`, `related_bug_id`, or `verification_status`. As a result, the supplied files cannot be loaded faithfully as-is; for example, `searchable_documents.csv` has no `external_id` or `body` columns. The normalized bug/comment/log/resolution records also have no corresponding canonical tables in `database/schema.sql`.

The existing smaller seed corpus (`database/seeds/seed_documents.json`, `database/seeds/seed_documents_full.json`, and `database/seeds/seed_minimal.csv`) is compatible with the flat search-document model. It is distinct from the supplied normalized bundle. `data/processed/issues.csv` is documented as containing real-provenance corpus rows and must remain explicitly non-synthetic.

## Baseline validation

Commands were run from the repository root on the current worktree:

| Command | Result |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -ra` | **173 passed, 15 skipped, 5 warnings** in 159.45 seconds. All 15 skips were PostgreSQL integration tests because localhost:5432 was unavailable. Warnings were the existing Starlette/httpx deprecation and pytest collection warnings for enum/model classes. |
| `.\.venv\Scripts\python.exe -m ruff check .` | Passed: `All checks passed!` |
| `.\.venv\Scripts\mypy.exe backend retrieval shared ai` | Failed before normal type checking: `ai\llm\client.py` is discovered under both `client` and `ai.llm.client`. |
| `docker compose config --quiet` | Passed: Compose configuration is valid. |
| `docker compose ps` | Could not connect to the Docker Desktop Linux engine; Docker runtime services could not be inspected or started. |

No database schema, extension, seed-load, embedding, or live retrieval check was run because Docker/PostgreSQL was unavailable. The passing unit tests therefore do not establish that the current local database or vector index is populated.

## Confirmed gaps and risks

1. **Normalized fixture ingestion is missing.** There is no importer for the supplied multi-file relational CSV bundle, no cross-file transaction/foreign-key load order, and no dry-run validation/report for that bundle.
2. **Canonical records are missing from the current schema.** The current `bug_reports` table is tied 1:1 to an investigation and is an intake record; it does not represent the supplied bug-history corpus or its comments/logs/resolutions. Searchable text exists in `indexed_documents`, but normalized fixture relationships are not persisted there.
3. **Provenance needs an explicit mapping.** The search-document schema has a `synthetic` boolean and metadata JSON, but the loader does not preserve bundle-level `data_origin`, lifecycle/review status, or explicit document type as typed values.
4. **Evaluation harnesses are not yet aligned.** `scripts/evaluate_retrieval.py` reads `data/duplicate_pairs.yaml`, resolves `expected_external_id`, and evaluates one expected document per pair. It does not read the supplied `retrieval_evaluation.csv` or calculate all its bug/document/type labels.
5. **Empty-index readiness is not exposed as a separate health contract.** Retrieval diagnostics can report source/backend/coverage information, but there is no `/ready` endpoint or explicit index-readiness API. Process health and populated-index readiness should not be conflated.
6. **Prometheus monitoring is absent.** Existing `/api/v1/metrics` is a JSON product metric summary, with no Prometheus exposition endpoint, `prometheus_client` dependency, scrape configuration, or Compose monitoring service found.
7. **Database-backed behavior remains unverified locally.** 15 tests skipped and Docker could not connect; real index counts, extension availability, model/vector compatibility against the running DB, and Prometheus scraping remain unconfirmed.
8. **Type-checking command is currently blocked.** The duplicate module-name error must be resolved in tooling invocation/package discovery before mypy can provide meaningful coverage.
9. **Documentation is inconsistent.** `docs/DEMO_REMAINING_WORK_PLAN.md` still describes SQLite + FTS5 as the retrieval target, while ADR-0007, the current retrieval code, schema, and Compose configuration specify PostgreSQL + pgvector.

## Recommended smallest safe Phase 1 change set

Do not replace the existing `indexed_documents`/`document_chunks` retrieval model or repurpose the investigation-intake `bug_reports` table. Before writing a migration, agree the canonical fixture entities and their stable keys. Then add an **additive** migration and matching fresh-install schema changes for the normalized synthetic source records (bugs, comments, logs, investigations, resolutions, and knowledge documents), preserving `data_origin`, source URI, document type, and review/verification state. Add an explicit relationship from each indexed search document to its canonical source (or an equivalent typed source-reference relation), while retaining the existing chunk-to-indexed-document foreign key. Keep all new records synthetic and distinguish candidate/proposed content from fixture-marked verified examples.

Phase 1 should also expose a read-only indexing-status query for indexed documents, chunks, missing/failed embeddings, configured model/dimension, and last successful indexing time. Avoid changing existing retrieval behavior, dropping/renaming tables, or loading the bundle during the schema phase. Acceptance should include repeatable fresh-schema/migration tests and assertions that synthetic provenance and parent/chunk relationships survive round trips.

**Phase order after Phase 0:** (1) additive canonical/provenance schema, (2) validated idempotent CSV import excluding duplicate ingestion of `searchable_documents.csv`, (3) real chunk embedding and status validation, (4) source-linked hybrid retrieval, (5) evaluation against the supplied CSV, (6) Prometheus metrics/readiness, (7) Compose scrape configuration and monitoring docs, with tests and documentation updated at each boundary.
