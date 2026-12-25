# BugLens --- Plan-Wise Implementation Report for OpenCode

**Scope:** Retrieval, database, synthetic knowledge corpus, embeddings,
hybrid search, Prometheus metrics, and time-series monitoring.

**Stack:** FastAPI, Python 3.12 preferred, PostgreSQL 16 + pgvector,
PostgreSQL full-text search, optional `pg_trgm`, Prometheus, optional
Grafana, Docker Compose. Reuse the existing React/Vite frontend and
current backend architecture.

## Objective

Build a reliable, local-first BugLens retrieval pipeline that ingests
synthetic bug reports and knowledge documents, embeds searchable chunks
using a real configured embedding model, retrieves evidence using hybrid
search, and exposes application/retrieval health metrics to Prometheus.

## Non-negotiable instructions for OpenCode

1.  Inspect the repository before editing: README, `AGENTS.md` or
    equivalent, Docker Compose, schema, loaders, embedding/reindex
    scripts, retriever, API routes, configuration, and tests.
2.  Reuse existing tables, routes, and abstractions where practical. Do
    not build a duplicate retrieval system.
3.  Preserve real data and its provenance. Never label
    `data/processed/issues.csv` or other real-corpus files as synthetic.
4.  Current Confluence-style pages are local synthetic demo documents
    unless a live integration is actually implemented and configured. Do
    not claim Jira, GitHub, or Confluence is connected without evidence.
5.  `docker compose up` may create an empty schema only. Add or document
    explicit ingestion and indexing commands; expose index readiness so
    an empty index is not mistaken for a working retrieval system.
6.  Use real embeddings from a configured model/provider. Never use
    random or zero vectors as placeholders. Query and document vectors
    must use compatible model versions and dimensions.
7.  Preserve source IDs, document type, source URI, provenance, review
    status, and chunk-to-source relationships.
8.  Keep hypotheses separate from confirmed causes. Similarity is not
    proof; only explicitly verified, evidence-supported resolutions may
    be described as verified.
9.  Prometheus labels must be bounded. Never label metrics with bug IDs,
    document IDs, user IDs, raw queries, stack traces, or arbitrary
    exception text.
10. Prometheus is the initial time-series metrics store. Do not add a
    second TSDB unless a specific requirement is documented.
11. Do not claim success without running tests/commands and reporting
    their real results.
12. Ask before destructive changes such as dropping tables, resetting
    Docker volumes, deleting data, or exposing monitoring ports
    publicly.

## Target architecture

``` text
Synthetic CSVs / approved existing data / local Markdown
             -> validate and normalize
             -> PostgreSQL canonical records + provenance
             -> chunk content
             -> real embedding model
             -> PostgreSQL + pgvector chunks/vectors
             -> semantic search + PostgreSQL FTS + optional pg_trgm
             -> merge, deduplicate, metadata filters
             -> optional cross-encoder reranker
             -> evidence-linked investigation response
             -> local draft RCA / Confluence-style page

FastAPI -> /metrics -> Prometheus time-series storage -> optional Grafana
```

### Data ownership

-   **PostgreSQL + pgvector:** bugs, comments, logs, RCA documents,
    local knowledge pages, investigation notes, resolutions, chunks,
    embeddings, provenance, review state, and indexing status.
-   **Prometheus:** numeric operational time series such as request
    rate, latency, ingestion counts, embedding/indexing failures, and
    retrieval result counts.
-   **Application logs:** detailed diagnostic messages and stack traces;
    do not put these in Prometheus labels.
-   **Grafana:** optional visualization layer. It is not required for
    core retrieval.

## Synthetic corpus

The synthetic bundle is expected to include:

  -----------------------------------------------------------------------
  CSV                                 Purpose
  ----------------------------------- -----------------------------------
  `bugs.csv`                          Synthetic bug reports

  `bug_comments.csv`                  Comments linked to bugs

  `bug_logs.csv`                      Synthetic logs linked to bugs

  `rca_documents.csv`                 Synthetic RCA documents

  `confluence_documents.csv`          Local synthetic Confluence-style
                                      pages

  `bug_investigations.csv`            Investigation notes and candidate
                                      causes

  `bug_resolutions.csv`               Synthetic resolution examples;
                                      respect each record's status

  `searchable_documents.csv`          Denormalized retrieval corpus;
                                      avoid duplicate ingestion

  `retrieval_evaluation.csv`          Queries and expected results

  `README.md`                         Relationships and loading notes
  -----------------------------------------------------------------------

Expected fixture counts at creation time were 500 bugs, 1,500 comments,
1,003 logs, 500 RCA docs, 500 local knowledge pages, 500 investigations,
275 resolution examples, 4,278 denormalized searchable docs, and 100
evaluation queries. These are expectations, not hard-coded assumptions:
inspect actual files and report differences.

**Ingestion rules:** inspect headers and schema first; use stable IDs;
validate required fields and foreign keys; retain
`data_origin=synthetic` and `synthetic://` source URIs; load
dependencies in order; make ingestion idempotent; avoid loading the same
content both from normalized files and `searchable_documents.csv`; never
overwrite real data; summarize inserted, updated, skipped, invalid, and
failed rows.

# Phase 0 --- Repository audit (do this first; no code changes)

### Tasks

-   Read repository instructions and README.
-   Map schema, initialization/migrations, loaders, chunking, embedding
    provider, reindex command, retriever, API endpoints, settings,
    tests, and Compose services.
-   Trace a query from API request to database retrieval and response
    assembly.
-   Determine whether Compose loads seed data or only creates schema.
-   Check current embedding model and vector dimension.
-   Check for existing Prometheus instrumentation and health/readiness
    routes.
-   Run existing tests and lint/type checks available in the repository.

### Deliverable

Create `docs/implementation/current_state.md` with current architecture,
key file paths, baseline test results, confirmed gaps, and risks. Do not
edit functional code until this audit is ready.

### Acceptance

The report describes actual repository behavior, not assumptions, and
records exact test commands/results.

# Phase 1 --- Database and provenance

### Tasks

-   Compare current schema with existing code before adding anything;
    avoid duplicate tables.
-   Ensure searchable chunks link to canonical source records.
-   Preserve source ID, document type, title/content, URI,
    `data_origin`, review/lifecycle status, content hash, timestamps,
    and embedding model metadata where feasible.
-   Validate vector dimensions against the configured embedding model.
-   Verify useful indexes for source IDs, type, status, provenance,
    foreign keys, vector search, and FTS where used.
-   Use the project's migration/schema conventions and safe idempotent
    changes.
-   Add or verify a status query for document/chunk/embedding counts,
    failed records, and last successful indexing time.

### Acceptance

Schema setup is repeatable; synthetic and real records are
distinguishable; chunks are traceable; incompatible vectors fail
clearly; no existing data is dropped.

# Phase 2 --- Synthetic data ingestion

### Tasks

-   Inspect the CSV bundle and current loader before modifying code.
-   Implement or update an explicit CLI command following project
    conventions.
-   Validate files before import; report rows read, inserted, updated,
    skipped, invalid, duplicate, and failed.
-   Respect relationships and foreign-key order.
-   Make repeat runs idempotent and add dry-run/validation mode if
    practical.
-   Do not ingest `searchable_documents.csv` in a way that duplicates
    content from canonical CSVs.
-   Document commands required after `docker compose up`.

### Acceptance

Two runs do not create duplicate logical records; relationships are
valid; actual counts are reported; invalid rows produce actionable
errors.

# Phase 3 --- Chunking and real embeddings

### Tasks

-   Reuse the current embedding implementation if correct.
-   Read provider/model settings from environment/configuration; never
    hard-code secrets.
-   Verify vector dimensions before insert.
-   Chunk long documents with configurable size/overlap; keep short
    records as one chunk where appropriate.
-   Store chunk order, source metadata, provenance, status, and content
    hash.
-   Batch requests with bounded retries and rate-limit handling.
-   Record per-document indexing state so failures can be retried.
-   Detect model/dimension changes; do not mix incompatible vector
    spaces without a migration plan.
-   Provide an idempotent reindex command and useful progress/status
    output.

### Acceptance

Every indexed chunk has text and a real compatible vector; reindexing
does not duplicate chunks; failures are visible and retryable; no fake
vectors are generated.

# Phase 4 --- Hybrid retrieval and evidence assembly

### Retrieval flow

1.  Validate and normalize the query.
2.  Retrieve semantic candidates through pgvector.
3.  Retrieve full-text candidates through PostgreSQL FTS.
4.  Use `pg_trgm` only if enabled and useful for typo tolerance.
5.  Apply appropriate metadata filters.
6.  Merge and deduplicate by canonical source/chunk identity.
7.  Optionally rerank with a configured cross-encoder; gracefully fall
    back if unavailable.
8.  Return evidence snippets with source ID/type, URI, provenance,
    status, and retrieval method.
9.  Build investigation responses from retrieved evidence and the bug
    report; explicitly state uncertainty and missing evidence.

### Acceptance

RCA and local knowledge pages are retrievable; duplicate chunks are
suppressed; empty index differs from no matching results; unverified
causes are not stated as confirmed facts.

# Phase 5 --- Retrieval evaluation

### Tasks

-   Inspect `retrieval_evaluation.csv` and its actual schema.
-   Run its queries through the actual retrieval pipeline.
-   Compute applicable Recall@5, Recall@10, MRR, and Precision@5 only
    when labels support the metric.
-   Report query count, empty-result count, missing expected IDs, and
    model/configuration.
-   Save machine-readable results and a human-readable report under the
    project's reports directory.
-   Add a small deterministic smoke subset for CI where practical.

### Acceptance

Metrics come from real runs; evaluation is repeatable; no unmeasured
quality claims are added to documentation.

# Phase 6 --- FastAPI Prometheus metrics

### Tasks

-   Reuse existing instrumentation if present.
-   Expose valid Prometheus exposition format at `GET /metrics`.
-   Verify `GET /health` and `GET /ready` or add them following existing
    API conventions. Health means process alive; readiness should
    reflect required dependencies and index status.
-   Instrument request counts/duration/status, ingestion, embedding,
    indexing, retrieval, reranking, investigation generation, and
    database errors.
-   Use counters, histograms, and gauges appropriately.
-   Use bounded labels such as `operation`, `document_type`, `status`,
    `search_method`, and `environment`.
-   Never use raw query text, IDs, dynamic URLs, stack traces, or
    arbitrary exception strings as labels.
-   Avoid double-counting requests and ensure instrumentation does not
    change application behavior.

### Candidate metric names

Follow existing names if already present; do not duplicate metrics
unnecessarily: - `buglens_http_requests_total` -
`buglens_http_request_duration_seconds` -
`buglens_csv_documents_processed_total` -
`buglens_embedding_requests_total` -
`buglens_embedding_duration_seconds` -
`buglens_documents_indexed_total` - `buglens_indexing_failures_total` -
`buglens_retrieval_requests_total` -
`buglens_retrieval_duration_seconds` -
`buglens_retrieval_results_count` -
`buglens_retrieval_empty_results_total` -
`buglens_reranking_duration_seconds` -
`buglens_investigation_duration_seconds` -
`buglens_knowledge_page_generation_duration_seconds` -
`buglens_database_errors_total`

### Acceptance

`/metrics` is valid and changes during real operations; labels stay
bounded; readiness does not falsely imply the index is populated;
success and failure paths are tested.

# Phase 7 --- Prometheus in Docker Compose

### Tasks

-   Add config at `monitoring/prometheus/prometheus.yml` or the existing
    project equivalent.
-   Add a Prometheus service using a pinned image tag consistent with
    project conventions.
-   Mount config read-only and configure scraping using the Compose
    service name/internal port, not `localhost` inside the Prometheus
    container.
-   Add a persistent volume if appropriate.
-   Keep services on the intended Compose network.
-   Keep Grafana optional; if included, provision a starter dashboard
    using metrics that actually exist.
-   Add PostgreSQL exporter only if database-level metrics are genuinely
    needed.
-   Document ports, startup/shutdown, URLs, and troubleshooting.
-   Avoid public exposure in production defaults.

### Acceptance

`docker compose config` succeeds; services start without breaking
existing ones; Prometheus target becomes healthy; a real metric is
queryable; existing volumes are not reset.

# Phase 8 --- Dashboard and alerts (optional after core monitoring)

Create panels for request rate, error rate, p50/p95/p99 latency,
retrieval latency/results, empty-result ratio, indexed documents/chunks,
embedding/indexing failures, and readiness. Add alerts only for
implemented metrics. Candidate alerts include elevated API
errors/latency, database unavailable, rising indexing failures,
unexpectedly high empty retrieval, and Prometheus target down. Base
thresholds on observed baselines or clearly label them as initial demo
values.

**Acceptance:** dashboard queries reference real metrics and alert rules
validate. Metrics show system behavior; they do not prove an AI
root-cause conclusion is correct.

# Phase 9 --- Tests, reliability, and security

-   Unit-test CSV validation, ID mapping, chunking, vector dimensions,
    result merging, deduplication, and metrics.
-   Integration-test PostgreSQL/pgvector where supported.
-   Test ingest → embed/index → semantic/full-text/hybrid retrieval.
-   Test malformed CSV, empty data, provider failure, database
    unavailable, and no-match cases.
-   Verify synthetic provenance and lifecycle status are preserved.
-   Test `/metrics`, `/health`, `/ready`, and Prometheus config.
-   Run ingestion/indexing twice and compare counts for idempotency.
-   Run existing formatter, linter, type checks, and test suite.
-   Check for committed secrets and high-cardinality metric labels.
-   Do not reset Docker volumes or delete data without explicit
    approval.

**Acceptance:** exact commands and test results are reported; errors are
understandable and recoverable; provenance remains intact.

# Phase 10 --- Documentation and handoff

Update/create files according to repository conventions: -
`docs/implementation/current_state.md` -
`docs/implementation/plan_and_status.md` -
`docs/retrieval/architecture.md` -
`docs/retrieval/ingestion_and_indexing.md` -
`docs/monitoring/prometheus.md` - `.env.example` with safe placeholders
only - README setup instructions as needed

Document architecture/data ownership, explicit data load and indexing
commands, embedding model and dimensions, index readiness, retrieval
flow, evaluation command, Prometheus scrape config, optional Grafana,
troubleshooting, environment variables, and current limitations. Clearly
state synthetic Confluence-style documents are not live Confluence
exports unless a real integration is actually configured.

# Recommended implementation order

  Order   Phase                          Priority     Outcome
  ------- ------------------------------ ------------ ------------------------------------------
  1       Phase 0: Audit                 P0           Repository-grounded current-state report
  2       Phase 1: Database/provenance   P0           Safe schema and traceability
  3       Phase 2: Ingestion             P0           Repeatable corpus loading
  4       Phase 3: Embeddings            P0           Real, compatible vectors
  5       Phase 4: Hybrid retrieval      P0           Evidence-linked search
  6       Phase 5: Evaluation            P1           Measured retrieval quality
  7       Phase 6: Metrics               P1           FastAPI instrumentation
  8       Phase 7: Prometheus Compose    P1           Working scraping
  9       Phase 8: Dashboard/alerts      P2           Operational visibility
  10      Phase 9: Testing               Continuous   Regression protection
  11      Phase 10: Documentation        P1           Team handoff

P0 = core/blocking; P1 = important for a reliable demo; P2 = optional
extension. Testing must happen throughout, not only at the end.

# Definition of done

-   [ ] Repository audit and baseline documented.
-   [ ] Synthetic and real provenance remain separate.
-   [ ] Ingestion is idempotent and reports real counts.
-   [ ] Real embeddings use the configured model and correct dimensions.
-   [ ] Every chunk is traceable to a source.
-   [ ] Semantic, full-text, and hybrid retrieval return source-linked
    evidence.
-   [ ] RCA and local knowledge pages are retrievable.
-   [ ] Empty index and empty results are distinguishable.
-   [ ] Retrieval evaluation reports actual computed metrics.
-   [ ] `/metrics`, health, and readiness behavior are tested.
-   [ ] Prometheus scrapes the application successfully.
-   [ ] Optional dashboards/alerts use real metrics.
-   [ ] Relevant tests, lint, and config checks are reported.
-   [ ] Setup and limitations are documented.
-   [ ] No unconfigured live integration is claimed.
-   [ ] No second TSDB is added without a documented requirement.

# OpenCode working protocol

1.  **First response:** report actual repository state, relevant files,
    working functionality, gaps, risks, and proposed phase order. Do not
    edit code until the audit is ready.
2.  Before each phase, list likely files to change and its acceptance
    checks.
3.  Implement one phase at a time with a focused diff.
4.  After each phase, report changed files, schema/API/config changes,
    exact commands, test results, blockers, and remaining work.
5.  Ask before destructive actions.
6.  If the plan conflicts with existing architecture, explain the
    conflict and choose the smallest compatible change.
7.  A file existing is not proof that a service works; a unit test is
    not proof Prometheus can scrape; vector count is not proof of
    retrieval quality.
8.  Stop at phase boundaries and summarize results unless the operator
    explicitly requests uninterrupted implementation.
9.  Final report must mark each phase `Done`, `Partial`, `Blocked`, or
    `Not started`, with evidence and commands.

## First task to execute

**Execute Phase 0 only.** Inspect the repository and write the
current-state inventory and gap analysis. Do not implement functional
changes yet. Once the audit is ready, propose the smallest safe Phase 1
change set.
