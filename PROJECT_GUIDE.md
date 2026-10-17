# BugLens — Complete Project Guide

> **What this document is:** a single, in-depth, self-contained explanation of the BugLens
> project — the problem it solves, how it is built, what actually works today, how to run it,
> and how to present it. It is written to be read top-to-bottom before a demo or viva, and to
> answer any question a reviewer, evaluator, or teammate might ask.
>
> **How to read it:** §1–§6 are the story and the big picture; §7–§12 are the technical deep
> dives; §13–§14 are how to run and test it; §15 is the presentation playbook (demo script,
> talking points, Q&A). A glossary is at the end.
>
> **Honesty note:** this guide reflects the **actual repository state**, not the aspiration.
> Where something is planned but not built, it says so explicitly. Nothing here is a guessed
> or fabricated result.

---

## Table of contents

1. [Executive summary](#1-executive-summary)
2. [The problem BugLens solves](#2-the-problem-buglens-solves)
3. [Who it is for & how it is differentiated](#3-who-it-is-for--how-it-is-differentiated)
4. [Status at a glance (what works today)](#4-status-at-a-glance-what-works-today)
5. [High-level architecture](#5-high-level-architecture)
6. [End-to-end request flow](#6-end-to-end-request-flow)
7. [The retrieval subsystem (the heart of the project)](#7-the-retrieval-subsystem-the-heart-of-the-project)
8. [The database & data model](#8-the-database--data-model)
9. [The HTTP API](#9-the-http-api)
10. [The AI planner & LLM layer](#10-the-ai-planner--llm-layer)
11. [The frontend](#11-the-frontend)
12. [Code intelligence & the test sandbox (planned)](#12-code-intelligence--the-test-sandbox-planned)
13. [Integrations: Confluence, Jira, GitHub, webhooks](#13-integrations-confluence-jira-github-webhooks)
14. [Datasets, seeding and evaluation](#14-datasets-seeding-and-evaluation)
15. [Security, safety & guardrails](#15-security-safety--guardrails)
16. [Testing & quality](#16-testing--quality)
17. [How to run it](#17-how-to-run-it)
18. [Configuration reference](#18-configuration-reference)
19. [Repository map](#19-repository-map)
20. [Presentation playbook](#20-presentation-playbook)
21. [Known limitations & roadmap](#21-known-limitations--roadmap)
22. [Glossary](#22-glossary)

---

## 1. Executive summary

**BugLens** turns a raw bug report into an **evidence-backed investigation**.

You give it a bug (a title, description, reproduction steps, a stack trace, maybe a Jira key
and a repo commit). BugLens then:

1. **Retrieves historical knowledge** — similar past defects, root-cause analyses, Jira issues,
   GitHub issues/PRs, and Confluence pages — using **hybrid search** (semantic vector search +
   full-text keyword search + fuzzy string matching), merged with **Reciprocal Rank Fusion**
   and optionally reranked.
2. **Localises code** — identifies candidate files/functions most likely to be relevant
   *(interface wired; implementation pending — see §12)*.
3. **Plans the investigation** — a deterministic *heuristic* planner by default, or a real LLM
   via OpenRouter, producing ranked hypotheses and ordered steps.
4. **Runs controlled tests** *(planned — see §12)* and captures real output.
5. **Produces a structured report** that separates **facts, hypotheses and unknowns**, attaches
   source provenance, states **retrieval diagnostics** and remaining **limitations** — and keeps
   a **human in control** of anything that changes code.

**The core principle** — and the strongest thing to say in a presentation — is:

> **An LLM's explanation is not proof.** Every conclusion must be grounded in retrieved
> records, code references, and actual test output. When evidence is thin, BugLens says so
> instead of inventing a root cause.

The system is a **modular monolith**: one FastAPI backend, one PostgreSQL + pgvector database,
one React frontend, with clearly bounded internal modules (`retrieval`, `ai`,
`code_intelligence`, `shared`).

### The one-sentence pitch

> **BugLens turns a bug report into an evidence-backed investigation by connecting historical
> bug knowledge, code intelligence, and explainable reporting — and it abstains honestly when
> the evidence isn't there.**

---

## 2. The problem BugLens solves

Bug investigation is slow and fragmented:

| Pain | Reality today |
|---|---|
| **Hidden history** | A similar bug may already have been fixed — but the knowledge is buried in Jira, Confluence, PRs or logs. |
| **Reports don't name code** | A bug description rarely identifies the responsible file or function. |
| **LLMs sound right while being wrong** | An AI-suggested root cause or patch can be convincing and completely wrong. |
| **Proof needs execution** | Proving a defect (or a fix) means running the right tests and capturing real output. |
| **Reviewers need traceability** | Every claim needs the evidence attached to it. |

BugLens connects these disconnected steps into one **traceable workflow**, and — crucially —
treats historical matches as **supporting context, not proof** that the current defect has the
same cause.

---

## 3. Who it is for & how it is differentiated

**Intended users**

- Developers investigating defects.
- QA / test engineers reproducing and verifying.
- Engineering leads reviewing recurring bugs and release risk.
- Evaluators / judges assessing a working research-engineering prototype.

**Positioning:** *Evidence-driven defect intelligence and fix-verification platform.* Jira
remains the system of record; BugLens adds intelligence **around** defects rather than
replacing anything.

**Intended differentiators**

1. **Evidence-backed explanations** — findings link to code locations, test output, historical
   issues and PRs.
2. **Explicit uncertainty and abstention** — missing evidence and blocked tests are reported,
   not hidden.
3. **Deterministic verdicts** — model hypotheses are separated from policy-based decisions.
4. **Traceability** — the chain *bug → retrieval evidence → hypotheses → code → tests → report*
   is preserved and auditable.
5. **Human in the loop** — no autonomous code changes; a reviewer decides.

> ⚠️ **For a presentation:** do **not** claim BugLens is the first tool of its kind. Sentry
> Seer, Atlassian Rovo and GitHub Copilot agents work in adjacent spaces. Position the value
> as *evidence quality + honest uncertainty handling + traceability* and demonstrate it.

---

## 4. Status at a glance (what works today)

This is the most important table for an honest presentation. Statuses: **Implemented** (works
and is tested), **In progress**, **Planned** (interface/docs only).

| Area | Status | Evidence / notes |
|---|---|---|
| `shared/` contracts (Pydantic models, enums, errors) | **Implemented** | `shared/api_contracts/models.py`, `shared/enums/status.py`, `shared/errors/`; 6 tests |
| HTTP API (health, investigations, report, search, webhooks) | **Implemented** | `backend/app/api/v1/*`; 30 backend tests |
| Investigation orchestration (synchronous) | **Implemented** | `backend/app/services/investigation_service.py` |
| Historical retrieval — **hybrid search** | **Implemented** | vector + keyword + fuzzy, weighted RRF, min-score, optional rerank — `retrieval/hybrid_search/` |
| Embeddings (sentence-transformers) + TF-IDF fallback | **Implemented** | `retrieval/embeddings/`; graceful fallback when the `ml` extra is absent |
| PostgreSQL + pgvector schema | **Implemented** | `database/schema.sql`, migrations `0003`/`0004`; 7 schema tests |
| Ingestion (JSON/CSV seeds, chunking, enrichment, stats) | **Implemented** | `retrieval/indexing/`, `retrieval/ingest/stats.py`, `scripts/load_seeds.py` |
| Confluence (REST client + sync + prune) | **Implemented** | `retrieval/integrations/confluence/`; 13 tests (mocked HTTP) |
| Jira / GitHub clients, webhooks (HMAC-verified, idempotent) | **Implemented** | `retrieval/integrations/jira|github/`, `retrieval/webhooks/` |
| Dedicated RCA retrieval | **Implemented** | `retrieval/hybrid_search/rca.py` |
| AI planner — heuristic | **Implemented** | `ai/workflows/investigation_graph.py` |
| AI planner — real LLM (OpenRouter/Ollama) | **Implemented, off by default** | `ai/llm/`; enabled with `LLM_PROVIDER=openrouter` + key |
| Frontend (React UI) | **Implemented** | 11 pages; 6 are API-driven, 5 are demo/static placeholders |
| Dockerfiles + compose (migrations on start, `INSTALL_ML`) | **Implemented, not built here** | Docker daemon was unavailable in this environment |
| **Code localisation** (`code_locations`) | **Planned** | `code_intelligence/` is README-only → report shows `[]` + a limitation |
| **Controlled test execution** (`test_runs`) | **Planned** | No runner exists; report shows `[]` + a limitation |
| LangGraph orchestration | **Planned** | `langgraph` is an optional extra; current workflow is a plain Python function |
| Candidate patch / PR creation | **Planned / out of scope for the demo** | — |
| End-to-end (cross-module) tests | **Planned** | `tests/` contains only a README |

**Bottom line for the demo:** the *intake → hybrid retrieval → plan → evidence report* slice is
real and tested. Code localisation and test execution are advertised through the contract and
the UI, but degrade honestly to empty + a stated limitation.

---

## 5. High-level architecture

### 5.1 Module map

```mermaid
flowchart LR
    U[User / Jira / GitHub] --> FE["frontend/<br/>React + Vite + TS"]
    FE -->|"REST /api/v1 (JSON)"| BE["backend/<br/>FastAPI"]
    BE --> SVC[services<br/>orchestration]
    SVC --> RET["retrieval/<br/>hybrid search + DB + integrations"]
    SVC --> CI["code_intelligence/<br/>localisation + tests (planned)"]
    SVC --> AI["ai/<br/>planner (heuristic or LLM)"]
    RET --> DB[("PostgreSQL 16 + pgvector<br/>+ tsvector + pg_trgm")]
    CI --> SBX["test sandbox<br/>(planned)"]
    CI --> REPO[(sample repo)]
    RET -.->|webhooks| BE
    SH["shared/<br/>contracts · enums · errors"] -.->|types used by everyone| FE
    SH -.-> BE
    SH -.-> RET
    SH -.-> AI
    SH -.-> CI
```

### 5.2 Responsibility boundaries (enforced by convention)

| Module | Owns | Must **not** do |
|---|---|---|
| `frontend/` | UI, API client, TS types | DB access, external APIs, business rules |
| `backend/` | HTTP API, validation, coordination, error handling | embedding/search internals, code parsing, prompt text |
| `ai/` | workflow, prompts, LLM client | HTTP routes, subprocess execution, verdict decisions |
| `retrieval/` | database, embeddings, hybrid search, integrations, webhooks | report rendering, code parsing, LLM planning |
| `code_intelligence/` | repo analysis, parsing, localisation, test execution, evidence | search, prompts, verdict decisions |
| `shared/` | contracts, enums, errors | **any** logic |

### 5.3 Design decisions that matter

- **Modular monolith, not microservices** — one deployable API, clear internal modules.
  Microservices are deferred until there is a demonstrated need (planned ADR-0001).
- **Single root `pyproject.toml`** — one install for all Python modules, with optional extras
  (`db`, `ml`, `ai`, `dev`).
- **Retrieval on PostgreSQL + pgvector** (ADR-0007, which supersedes the earlier
  SQLite/FTS5 plan in ADR-0006): local `sentence-transformers` embeddings, `tsvector`
  full-text, `pg_trgm` fuzzy, fused with RRF.
- **Metadata-only handoff** — every cross-module payload is a Pydantic model from
  `shared/api_contracts/`; modules call each other's **public functions**, never internals.

---

## 6. End-to-end request flow

This is the sequence you should be able to narrate in a demo. It is the **actual** implemented
path for `POST /api/v1/investigations`.

```mermaid
sequenceDiagram
    participant U as User (React UI)
    participant B as FastAPI backend
    participant S as investigation_service
    participant R as retrieval
    participant DB as PostgreSQL + pgvector
    participant CI as code_intelligence
    participant AI as ai planner
    participant RE as repository

    U->>B: POST /api/v1/investigations {title, description, ...}
    B->>B: Pydantic validation (InvestigationCreateRequest)
    B->>S: create_investigation(request, repository)
    S->>RE: create(record)  (status = PENDING)
    S->>R: build_query + search_evidence(query, sources)
    R->>DB: vector + keyword + fuzzy retrieval (source-filtered)
    DB-->>R: candidates
    R->>R: weighted RRF → min-score → (optional) rerank → hydrate
    R-->>S: (history_matches, RetrievalDiagnostics)
    S->>CI: localize(request, matches)
    CI-->>S: []  (planned → honest empty)
    S->>AI: get_planner(settings) → run_investigation(..., planner=)
    AI-->>S: InvestigationPlan (facts / hypotheses / steps / unknowns)
    S->>RE: save_plan(...), save_history_matches(...), save_retrieval_diagnostics(...)
    S-->>B: InvestigationSummary {id, status=PENDING, ...}
    B-->>U: 201 Created

    U->>B: GET /api/v1/investigations/{id}/report
    B->>S: get_investigation_report(id, repository)
    S->>RE: load record, plan, matches, diagnostics
    S->>S: limitations = static caveats + retrieval_limitations(diagnostics)
    S-->>B: ReportResponse
    B-->>U: 200 OK (report)
```

**Key behaviours visible in this flow**

- The investigation is created as `PENDING` and the whole slice runs **synchronously** — the
  demo backend plans inline rather than via a background worker.
- Retrieval never fails the request: on any error it returns `[]` plus a diagnostic saying the
  index was unreachable.
- Code locations and test runs are `[]` today, and the report **says why** in `limitations`.
- The report carries a `retrieval` block (diagnostics) explaining *how* the evidence was found.

---

## 7. The retrieval subsystem (the heart of the project)

This is the most technically interesting part of BugLens and the best thing to demo. Entry
point: `retrieval/hybrid_search/search.py::search_history_detailed`.

### 7.1 The retrieval pipeline, stage by stage

```mermaid
flowchart TD
    Q[query: title + description + repro + stack trace] --> N[normalize_sources]
    N --> AV[source_availability check]
    AV --> S1["1 · vector search<br/>pgvector cosine (or TF-IDF fallback)"]
    AV --> S2["2 · keyword search<br/>tsvector / plainto_tsquery"]
    AV --> S3["3 · fuzzy search<br/>pg_trgm similarity ≥ 0.05"]
    S1 --> F[weighted RRF fusion]
    S2 --> F
    S3 --> F
    F --> M["min-score threshold<br/>(default 0.01, normalized)"]
    M --> RR["optional rerank<br/>(cross-encoder, else lexical fallback)"]
    RR --> H[hydrate documents → HistoryMatch]
    H --> OUT["RetrievalOutcome<br/>matches + stages + diagnostics"]
```

The **exact ordered stages** inside `search_history_detailed`:

1. Resolve settings; `top_k` defaults to `retrieval_top_k` (10); start a `RetrievalOutcome`.
   Blank query → return immediately.
2. **Normalise the source filter** (case-insensitive, unknown values dropped).
3. Open a connection if the caller didn't supply one.
4. **Check source availability** and record `sources_searched` / `sources_unavailable`.
   If the caller explicitly asked for sources and none are searchable → return early.
5. Cap candidates at `retrieval_candidate_limit` (50).
6. **Run the three retrievers in isolation.** Each stage is wrapped in `try/except`, so one
   failing retriever is recorded as `FAILED` and the others still contribute. This is what
   makes the result *diagnosable* instead of a silent empty list.
7. Compute participating weights (only retrievers that returned results).
8. **Weighted RRF fusion** → `fused_candidates`.
9. Normalise fused scores to `[0, 1]`.
10. **Minimum-score filter** — weak matches are dropped rather than dressed up as strong.
11. Size the rerank pool (`max(top_k, reranker_max_candidates)` when reranking is on).
12. **Hydrate** the surviving ids into full documents → `HistoryMatch` objects (with
    provenance: source type, external id, space, component, section, root cause, resolution,
    last-modified).
13. **Rerank** and truncate to `top_k`. The reranker reports its *real* mode.
14. If an `investigation_id` was given, persist `source_references` (the provenance links).
15. Return the `RetrievalOutcome` (matches + stages + diagnostics); always close an owned
    connection.

### 7.2 Weighted Reciprocal Rank Fusion

Each retriever returns a ranked list of document ids. RRF combines them by rank, not by raw
score, so the three retrievers don't need comparable scales:

```
score(id) = Σ   weight_r / (k + rank_r(id))        k = 60 (default), r ∈ {vector, keyword, fuzzy}
```

- `retrieval/rrf.py::rrf(rankings, k=60, weights=None)`
- `max_rrf_score(...)` gives the theoretical maximum, and `normalize_scores(...)` scales the
  fused scores to `[0, 1]` so the min-score threshold is meaningful and comparable across
  queries.
- Weights come from `RETRIEVAL_WEIGHT_VECTOR/KEYWORD/FUZZY` (all `1.0` by default). This lets
  you bias the blend without code changes — a clean talking point.

### 7.3 The three retrievers

| Retriever | File | Mechanism | Notes |
|---|---|---|---|
| **Vector (semantic)** | `semantic.py` | pgvector cosine: `1 - (embedding <=> query)` over `indexed_documents`, **plus** chunk-level hits folded back to their parent document | Falls back to deterministic **TF-IDF** when embeddings are unavailable |
| **Keyword** | `keyword.py` | Postgres `tsvector` with `plainto_tsquery('english', …)`, ranked by `ts_rank`, normalised by the top score | Great for exact error strings / technical terms |
| **Fuzzy** | `fuzzy.py` | `pg_trgm` `similarity()` on title and the first 2 000 chars of body, `GREATEST(...)`, floor `MIN_SIMILARITY = 0.05` | Tolerates slightly different error text / naming |

All three are **source-aware** (any subset of the six `SourceType`s) and **skip
soft-deleted rows** (`indexing_status = 'DELETED'`).

### 7.4 Section-level chunking

Long documents are split into sections (`chunker.py`) and stored in `document_chunks` with
their own embeddings (`RETRIEVAL_CHUNK_SIZE = 800`, `RETRIEVAL_STORE_CHUNKS = true`). Semantic
search matches chunks as well as whole documents and returns the **best section heading** per
document — so a match can point at *"Root cause"* inside a page, not just the page. This is a
strong differentiator to show in the UI (`HistoryMatch.section`).

### 7.5 Reranking — and why the *mode* matters

`retrieval/reranking/cross_encoder.py` exposes `rerank_with_status(query, matches, *,
max_candidates)` → `(matches, mode, error)` with modes:

| Mode | Meaning |
|---|---|
| `disabled` | `RERANKER_ENABLED=false` (default) |
| `cross_encoder` | A real cross-encoder model reranked the results |
| `lexical_fallback` | The cross-encoder was requested but failed; a deterministic TF-IDF cosine rerank was used instead |
| `unavailable` | Reranking failed and fallback was disabled |
| `not_applicable` | Fewer than two matches |

> **Why the laboured honesty?** So a fallback is **never** mislabelled as a real cross-encoder.
> This directly serves the "never present similarity as proof" principle. `score` (fusion)
> and `rerank_score` (reranker) are kept as **separate** fields.

### 7.6 Embeddings — and the graceful fallback

`retrieval/embeddings/pipeline.py`:

- `EmbeddingStatus`: `EMBEDDED | FAILED | STALE | SKIPPED | NOT_REQUESTED | UNKNOWN`.
- `embed_texts_batched(...)` embeds in batches with retries/backoff and returns an
  `EmbeddingOutcome`. It **never raises** for missing dependencies: if
  `sentence-transformers` isn't installed, it returns a `SKIPPED`/`FAILED` outcome instead.
- The search layer then reports `embedding_backend = "pgvector+<model>"` or
  `"tfidf-fallback"` so the caller always knows which path produced the results.

**Why this matters for evaluation:** on a fresh machine or the default Docker image, semantic
search degrades to TF-IDF + keyword + fuzzy and says so — the app keeps working, and nothing
pretends to be a neural embedding.

### 7.7 Dedicated RCA retrieval

`retrieval/hybrid_search/rca.py` answers *"what did we do last time something like this
happened?"*:

- Defaults the source filter to `("RCA", "CONFLUENCE")` — the two sources holding post-mortem
  material.
- `structured_only=True` keeps only documents that actually carry a `root_cause` or
  `resolution` (over-fetching ×3 so the `top_k` is still honoured), so an RCA pass isn't padded
  with pages that merely mention the incident.

### 7.8 Retrieval diagnostics (the contract that makes it auditable)

`RetrievalOutcome` (and its API projection `RetrievalDiagnostics`) carries:

| Field | Meaning |
|---|---|
| `retrieval_methods` | Which of `vector / keyword / fuzzy` actually ran |
| `stages` / `method_errors` | Per-stage status (`ok`/`failed`/`skipped`) and error text |
| `reranker` / `reranker_error` | The reranker's real mode + any error |
| `embedding_backend` | `pgvector+…` or `tfidf-fallback` |
| `sources_requested` / `sources_searched` / `sources_unavailable` | Source-filter accounting |
| `fused_candidates` / `returned` | How many candidates were fused vs returned |
| `ok` | `False` if any stage failed |

The backend then converts these into **reader-facing report limitations**
(`investigation_service.retrieval_limitations`), e.g. naming a missing retriever, an unavailable
source, a lexical-fallback reranker, or explaining a *clean* empty result versus a *failed*
search. **This is the feature that most distinguishes BugLens from "just call an LLM".**

---

## 8. The database & data model

PostgreSQL 16 + **pgvector** + built-in full-text (`tsvector`) + **pg_trgm**. There are **no
PostgreSQL enum types** — every constrained column is `text` with an inline `CHECK ... IN
(...)`, kept in sync with `shared/enums/status.py` and verified by `database/tests/test_schema.py`.

### 8.1 Tables (12)

| Table | Purpose | Notable columns |
|---|---|---|
| `investigations` | One investigation per submitted bug | `status`, `verification_status`, `repo_url`, `commit_sha`, `run_error`, timestamps |
| `bug_reports` | The submitted report (1:1 with investigation) | `title/description/repro_steps/stack_trace` (length-checked), `source`, `jira_key` |
| `indexed_documents` | The searchable corpus (one row per `source_type + external_id`) | `stream body`, `affected_files text[]`, `synthetic`, provenance (`source_system`, `space_key`, `project_key`, `component`, `metadata jsonb`, `source_modified_at`), `indexing_status`, `embedding_status/model/dim`, `chunk_count`, **`embedding vector(384)`**, **generated `tsv tsvector`** |
| `document_chunks` | Section-level chunks for better semantic hits | `chunk_index`, `content`, `heading`, `embedding vector(384)`, `embedding_status/model` |
| `source_references` | Provenance links between an investigation and the documents it used | `document_id`, `source_type`, `external_id`, `source_url`, `snippet`, `score` |
| `code_evidence` | Candidate code locations (planned to fill) | `file_path`, `symbol`, `start_line`, `end_line`, `commit_sha` |
| `investigation_hypotheses` | Hypotheses with status/confidence | `statement`, `status`, `confidence` |
| `investigation_plans` | The planner output (1:1) | `facts/hypotheses/steps/unknowns jsonb`, `source` (`heuristic`/`llm`/`fallback`), **`retrieval jsonb`** |
| `test_runs` | Captured test executions (planned to fill) | `command`, `commit_sha`, `outcome`, counts, `stdout/stderr` |
| `webhook_events` | Ingested webhook events | `provider`, `external_event_id` (unique → idempotent), `payload`, `signature_valid` |
| `review_decisions` | Human review audit | `decision`, `reviewer`, `comment` |
| `embedding_runs` | Audit of embedding batches | `model`, `dim`, `status`, counters, `error` |

### 8.2 Indexes that make hybrid search work

- **GIN on `tsv`** → fast full-text (`idx_documents_tsv`).
- **GIN trigram on `title`** (and chunk `heading`) → fast fuzzy (`idx_documents_title_trgm`,
  `idx_chunks_heading_trgm`).
- **ivfflat on `embedding vector_cosine_ops`** (`lists = 100`) on both documents and chunks →
  approximate nearest-neighbour vector search (`idx_documents_embedding`, `idx_chunks_embedding`).
- Filters/joins: `source_type`, `embedding_status`, `source_modified_at`.

### 8.3 Migrations

| File | Change |
|---|---|
| `0001_baseline.sql` | Baseline marker (no-op). |
| `0002_investigation_plans.sql` | `investigation_plans` table + updated-at trigger. |
| `0003_searchable_document_model.sql` | Source identity + metadata + embedding state columns, chunk `heading`, new indexes, `embedding_runs`. |
| `0004_investigation_retrieval.sql` | `investigation_plans.retrieval jsonb`. |

`scripts/migrate.py` applies pending migrations (tracked in a `schema_migrations` table) and
bootstraps a fresh database with `schema.sql`. The backend container runs it on start, so an
existing database volume is upgraded automatically.

---

## 9. The HTTP API

Base prefix: **`/api/v1`**. Every request/response body is a model from
`shared/api_contracts/models.py`. Errors use **one envelope** for the whole API.

### 9.1 Endpoints

| Method | Path | Status | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/health` | 200 / 503 | Liveness + component status (`database`, `llm`) |
| `POST` | `/api/v1/investigations` | 201 | Submit a bug; create + run the investigation slice |
| `GET` | `/api/v1/investigations/{id}` | 200 / 404 | Status, steps, verification |
| `GET` | `/api/v1/investigations/{id}/report` | 200 / 404 | The structured evidence report |
| `POST` | `/api/v1/search` | 200 / 503 | Search indexed history directly; returns results + diagnostics |
| `POST` | `/api/v1/webhooks/{provider}` | 202 | Ingest a Jira/GitHub webhook (HMAC-verified, idempotent) |

### 9.2 The error envelope

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "…", "details": [ { "field": "title", "issue": "…" } ] } }
```

| Code | HTTP |
|---|---|
| `VALIDATION_ERROR` | 400 |
| `UNAUTHORIZED` | 401 |
| `NOT_FOUND` | 404 |
| `CONFLICT` | 409 |
| `UNPROCESSABLE_ENTITY` | 422 |
| `RATE_LIMITED` | 429 |
| `UPSTREAM_ERROR` | 502 (503 when passed explicitly, e.g. the search endpoint can't reach the DB) |
| `SANDBOX_ERROR` | 503 |
| `INTERNAL_ERROR` | 500 |

FastAPI's default `422 {"detail": …}` is **overridden** so that even request-validation
failures use the shared `400 VALIDATION_ERROR` envelope — one shape for the frontend to parse.

### 9.3 Core contracts (field-level)

- **`InvestigationCreateRequest`** — `title` (1–200), `description` (1–10 000), `repro_steps`
  (≤5 000), `stack_trace` (≤20 000), `source` (`SourceType`, default `MANUAL`), `jira_key`
  (pattern `^[A-Z][A-Z0-9]+-\d+$`), `repo_url` (http/https), `commit_sha` (7–40 hex),
  `sources: list[SourceType] | None` (retrieval source filter).
- **`HistoryMatch`** — `record_id`, `title`, `source_url`, `source_type`, `score`, `snippet`,
  `synthetic`, `affected_files`, plus provenance `external_id`, `space`, `component`,
  `section`, `root_cause`, `resolution`, `source_modified_at`, `rerank_score`.
- **`InvestigationPlan`** — `facts: list[str]`, `hypotheses: list[Hypothesis]`,
  `steps: list[InvestigationStep]`, `unknowns: list[str]`, `source: heuristic|llm|fallback`.
- **`ReportResponse`** — `bug`, `commit_sha`, `test_outcome`, `verification_status`,
  `review_decision`, `facts`, `hypotheses`, `unknowns`, `history_matches`, `code_locations`,
  `test_runs`, `limitations`, **`retrieval: RetrievalDiagnostics | None`**, `policy_version`,
  `generated_at`.
- **`SearchRequest`** — `query` (1–4 000), `sources`, `top_k` (1–50, default 10),
  `investigation_id`.
- **`SearchResponse`** — `results`, plus the same diagnostics fields + `elapsed_ms`,
  `generated_at`.

> Contract rule for the team: **no one changes a field, endpoint, status value or table name
> without updating the contract docs and telling the team** (`docs/api/README.md`).

---

## 10. The AI planner & LLM layer

### 10.1 The workflow (`ai/workflows/investigation_graph.py`)

`run_investigation(bug, history_matches, code_locations, *, planner=None) -> InvestigationPlan`.
It is a plain Python function today (LangGraph remains an optional extra / future step).

- If a `planner` is supplied, it is called inside a `try/except`; if it returns an
  `InvestigationPlan`, that is used.
- **Otherwise — or if the planner raises or returns nothing — it falls back to the
  deterministic `heuristic_plan`.** An investigation request can therefore **never fail
  because of the model.**

### 10.2 The heuristic planner (default, fully offline)

Deterministic and testable:

- **facts** — always records the user-reported title/details; adds supplied repro steps, a
  clearly-labelled stack-trace fact, one fact per history match and per code location.
- **hypotheses** — one per history match ("may share a pattern with …") and one per code
  location, **ranked** by term overlap with the bug text, then by match score, then insertion
  order. `Hypothesis.status` defaults to `PROPOSED`.
- **steps** — five ordered `PENDING` steps (reproduce → trace execution path → inspect code →
  compare/search history → run tests), with wording adapted to what evidence was supplied.
- **unknowns** — always includes "root cause has not been independently verified" and "no test
  results were supplied", and adds an explicit unknown when there were no history matches or no
  code locations.

### 10.3 The LLM layer (`ai/llm/`)

- **Provider-agnostic:** `OpenRouterProvider` and `OllamaProvider` behind a common
  `complete()` interface; `get_provider(settings)` returns `None` for `heuristic` (the
  default), which is how the plan silently falls back.
- **`plan_with_llm`** builds the prompt, calls the model, parses and validates JSON into an
  `InvestigationPlan`, and **forces `source = "llm"`**. On *any* error it returns `None`.
- **`call_llm`** retries once, surfaces quota errors as `RATE_LIMITED`, and after exhaustion
  raises `UPSTREAM_ERROR`. It logs provider/model/latency/token counts — **never keys**.
- **Prompt safety:** the prompt wraps all bug/retrieved content in `<untrusted_data>`
  delimiters and instructs the model to treat it strictly as data (prompt-injection guard).
  The prompt is versioned (`PROMPT_VERSION = "v1"`).

> Demo tip: leave `LLM_PROVIDER=heuristic` for a reliable offline demo, and mention that the
> real LLM path exists behind a single env var and degrades automatically.

---

## 11. The frontend

React 18 + Vite + TypeScript + Tailwind, with react-router v6. A **thin client**: it talks only
to `/api/v1/*` and never touches the DB, an LLM, or Jira/GitHub directly.

### 11.1 Pages (11) and routes (12)

| Route | Page | Data-backed? |
|---|---|---|
| `/` | `DashboardPage` | ✅ health + recent investigations |
| `/submit` | `SubmitBugPage` | ✅ create investigation |
| `/investigations` | `InvestigationsListPage` | ✅ remembered investigations (localStorage) + refresh |
| `/investigations/:id` | `InvestigationPage` | ✅ polling status + steps |
| `/investigations/:id/report` | `ReportPage` | ✅ full evidence report |
| `/reports` | `ReportsPage` | ✅ report library |
| `/graph` | `CodeGraphPage` | ❌ hard-coded demo data (ReactFlow) |
| `/test-verification` | `TestVerificationPage` | ❌ static placeholder |
| `/repositories` | `RepositoriesPage` | ❌ static demo inventory |
| `/integrations` | `IntegrationsPage` | ❌ static catalogue |
| `/settings` | `SettingsPage` | ❌ local-only toggles |

### 11.2 Client plumbing

- `services/apiClient.ts` — `request<T>()` with `BASE_URL = VITE_API_BASE_URL ??
  'http://localhost:8000/api/v1'`, an `ApiError` class (`code`, `status`, `details`), and
  `NETWORK_ERROR` on fetch failure.
- `services/investigations.ts` — `getHealth`, `createInvestigation`, `getInvestigation`,
  `getReport`, `searchEvidence`, plus `rememberInvestigation` /
  `getRememberedInvestigations` (recent-work history in `localStorage`).
- `hooks/useInvestigation.ts` — polls `GET /investigations/{id}` every **1500 ms** and stops
  when the status is terminal (not `PENDING`/`RUNNING`).
- Types in `types/*.ts` mirror the Python contracts (enums, `HistoryMatch`,
  `RetrievalDiagnostics`, `SearchRequest/Response`, `ReportResponse`).

### 11.3 UI details worth showing

- **`StatusBadge`** — one component maps every status union to a labelled, coloured pill.
- **`StepList`** — ordered steps with per-status icons, a connector line, and elapsed duration.
- **`EvidenceCard`** — a `HistoryMatch` with source label, a **`SyntheticTag`** when the data is
  synthetic, a similarity **`ScoreBar`**, a clamped snippet, `affected_files` chips and an
  external link.
- **`ErrorBanner`** — `role="alert"`, error code chip, per-field `details`, optional retry.
- The design system is a dark "BugLens" palette (accent green `#00ff88`) defined in
  `tailwind.config.js`.

**Honest caveat for a demo:** five pages are static placeholders. Present them as *"UI surface
for planned capabilities"* — do not claim the graph, repository indexing or test feed are live.

---

## 12. Code intelligence & the test sandbox (planned)

This is the one module that is **deliberately a stub**, and saying so is part of BugLens'
credibility discipline.

- `code_intelligence/` contains **only README files** — no `localize`, parsing, symbols,
  repository, evidence or test-runner code, and no tests.
- The backend adapter `evidence_service.localize()` tries to import
  `code_intelligence.localization`; the import fails and it **returns `[]`** (gracefully — the
  investigation still completes).
- Consequently, reports show `code_locations: []` and `test_runs: []`, and both appear in
  `limitations`. The API contract and the UI are already shaped to receive them.

**Planned design (documented in the module READMEs):**

- `repository/repo.py` — open a repository and verify a commit; operate **only** on
  `sample_repo/`.
- `parsing/ast_indexer.py` — index file paths, symbols, functions/classes and test locations
  (Python `ast` first; `tree-sitter` for other languages).
- `symbols/localize.py` — `localize(bug, history) -> list[CodeLocation]`, deterministic, returns
  `[]` below a confidence threshold.
- `test_runner/` — an **allow-list** of permitted `pytest` invocations, run in a sandbox with
  resource limits; capture command, commit, exit code, stdout/stderr, counts, timestamps. Never
  run an LLM-supplied command; never fake a result.
- A **test sandbox container** (`docker/sandbox.Dockerfile`, planned) — Docker is treated as
  reproducible isolation, **not** as a complete security boundary for hostile code (stronger
  isolation such as gVisor is a production consideration).

> ⚠️ `sample_repo/` is currently **empty**, and `docker/sandbox.Dockerfile` does not exist yet.
> These are prerequisites for the code-intelligence slice.

---

## 13. Integrations: Confluence, Jira, GitHub, webhooks

### 13.1 Confluence (`retrieval/integrations/confluence/`)

- **Client** — Confluence Cloud REST client with basic auth: exponential backoff on `429`/`5xx`
  (capped at 30 s), fail-fast on other `4xx`, and cursor pagination via `_links.next`.
- **CQL builder** — `build_cql(spaces=, cql=, since=, extra=)` produces e.g.
  `type = page AND space in ("ENG") AND lastModified >= "…"`.
- **Mapping** — `page_to_document(...)` normalises a page into a `Document` (space key, version
  number/date, labels, ancestors, `source_modified_at`). Live pages are `synthetic=false`;
  exported/seeded pages stay `synthetic=true`.
- **Sync** — `sync_confluence(conn, …, full=False, prune=None)` fetches → loads (with stats
  merge) → optionally **prunes** pages that disappeared from a *full* sync (via
  `mark_documents_deleted`) → commits. Incremental by default; pruning only on `--full` so a
  partial run can never delete live documents.
- **CLI** — `scripts/sync_confluence.py` (`--spaces --cql --since --full --prune --limit
  --no-embed --chunks --reembed --json`), exits non-zero when the sync reported errors.

**Safety detail to highlight:** if credentials are missing, the sync **fails fast** with a clear
error rather than silently doing nothing.

### 13.2 Jira & GitHub clients

- `jira/client.py` — `fetch_issues(jql, limit)` via Jira REST v3, flattening Atlassian Document
  Format to text.
- `github/client.py` — `fetch_issues(repo, state, limit)` (issues **and** PRs) and
  `fetch_commits(repo, limit)`.

### 13.3 Webhooks

- `retrieval/webhooks/verify.py` — HMAC-SHA256 signature verification, **fail-closed**
  (GitHub `sha256=<hex>`, Jira bare hex).
- `retrieval/webhooks/handler.py` — derives a stable event id/type, verifies the signature,
  and stores the event **idempotently** (`ON CONFLICT (provider, external_event_id) DO NOTHING`)
  using the `webhook_events` table. The API returns `202` with `{status, event_id, duplicate}`.

---

## 14. Datasets, seeding and evaluation

### 14.1 Where the "historical knowledge" comes from

| Source | Size | Shape |
|---|---|---|
| `database/seeds/seed_documents.json` | 6 hand-written synthetic docs | Default corpus; loads instantly |
| `database/seeds/seed_documents_full.json` | 500 synthetic | Generated, all `synthetic=true`, referencing `sample_repo/` paths |
| `database/seeds/seed_minimal.csv` | 50 real | Sampled from Mozilla/SWE-bench |
| `data/processed/issues.csv` | ~49 700 rows (~71 MB) | Full corpus mapped to the `Document` shape (Mozilla archive + SWE-bench Lite) |
| `archive (10)/` (gitignored) | 32 426 usable Mozilla bug reports | Imported as `JIRA`, `synthetic=false` |

Provenance: **Mozilla/Netscape bug archive** (`fix.csv`/`sev.csv`) and **SWE-bench Lite**
(HuggingFace), whose `affected_files` are derived from each instance's gold `patch`.

### 14.2 Ingestion pipeline

`scripts/load_seeds.py` → `retrieval/indexing/loader.py`:

- Normalises each record to a `Document` (content hash, source metadata, timestamp).
- **Idempotent:** a document whose hash, embedding and chunk count are unchanged is skipped.
- **Chunks** long bodies (`chunker.py`) and optionally embeds documents **and** chunks in one
  batched call.
- Folds `root_cause` / `previous_fix` / `comments` into the searchable `body` (`enrichment.py`) —
  a key reason past *fixes and comments* are findable, not just titles.
- Never destructive: a failed re-embed keeps the old vector and marks it `STALE`/`FAILED`.
- Returns an **`IngestStats`** report (discovered / inserted / updated / skipped / deleted /
  chunks / embeddings / failures / errors) with an `ok` flag; the CLI exits non-zero on failure.
  **An empty index is never reported as success.**

### 14.3 Evaluation

`scripts/evaluate_retrieval.py` scores `search_history` against `data/duplicate_pairs.yaml`
(35 labelled `query → expected_external_id` pairs). Latest recorded run over the full corpus
(32 755 docs, **keyword + fuzzy only, no embeddings**):

```
Recall@10      : 1.000  (35/35)
MRR            : 0.957
mean Precision@10 : 1.000
```

Caveat to state honestly: the fuzzy `pg_trgm` stage is O(n) per query (~6 s at 32 k docs) — fine
for the evaluation and the demo corpus, but a real deployment wants the vector index to carry
more of the load.

---

## 15. Security, safety & guardrails

BugLens' credibility comes from these guardrails — lead with them if asked "what stops the AI
from lying?"

| Risk | Guardrail |
|---|---|
| **Hallucinated root cause** | Hypotheses are labelled `PROPOSED`; `unknowns` always include "root cause not independently verified". |
| **Similarity mistaken for proof** | Matches are *supporting context*; the report says so; `synthetic` data is tagged in the UI. |
| **Prompt injection** | All external content (bug text, retrieved records, repo files) is untrusted data — wrapped in `<untrusted_data>` and never able to override policy. |
| **Unsafe code execution** | Allow-listed test commands only; sandbox with resource/network limits (**planned**). Never run an LLM-supplied command. |
| **Secret leakage** | Secrets live only in env/`.env` and compose runtime injection; `.dockerignore` excludes `.env`/keys; a schema test **bans secret-like columns**; LLM telemetry logs provider/model/latency/tokens, **never keys**. |
| **Wrong repo/commit** | Commit SHAs are validated (7–40 hex) and recorded on the investigation. |
| **API quota exhaustion** | Detect (bounded `RATE_LIMITED`/`UPSTREAM_ERROR`), minimised calls, automatic deterministic fallback. |
| **Fabricated test results** | Nothing claims a test passed unless it actually ran and the captured output supports it (**planned runner**). |
| **Autonomous unsafe edits** | No code changes are made; a human reviews and decides. |
| **Silent failure** | Empty results carry diagnostics and limitations; ingestion and search report their own health. |

---

## 16. Testing & quality

### 16.1 Current test totals

| Layer | Files | Tests collected | Notes |
|---|---|---|---|
| `backend/tests/` | 5 + conftest | 31 | API, services, evidence wiring |
| `ai/tests/` | 2 | 20 | planner graph + LLM client |
| `shared/tests/` | 1 | 6 | contracts & enums |
| `retrieval/tests/` | 10 + conftest | 56 | chunker, RRF, TF-IDF, conformance, confluence, RCA, webhooks; **5 need live Postgres** |
| **Default `pytest` total** | | **113 collected → 108 passed, 5 skipped** | The 5 skips are the DB-backed retrieval tests |
| `database/tests/` | 1 | 7 | **run separately** (not in `testpaths`) — schema/contract checks |
| `frontend/` | 2 | 10 | Vitest + Testing Library |

Commands and results (verified):

```powershell
.venv\Scripts\python.exe -m ruff check .             # All checks passed
.venv\Scripts\python.exe -m pytest -o addopts="" -q  # 108 passed, 5 skipped
.venv\Scripts\python.exe -m pytest -o addopts="" database\tests -q   # 7 passed
cd frontend; npm test -- --run ; npm run build ; npm run lint        # 10 passed / build OK / lint clean
docker compose config -q                             # OK
```

### 16.2 Test design that is worth mentioning

- **Hermetic by default:** embedding-dependent tests force
  `RETRIEVAL_EMBEDDINGS_ENABLED=false` so results are deterministic and offline.
- **DB tests skip gracefully** when Postgres is unreachable instead of hanging.
- Confluence is tested with `httpx.MockTransport` — no network, no credentials.
- The API suite stubs the retrieval seam (`search_evidence`) so API tests never need a database.

### 16.3 Known gaps (say these before someone else finds them)

- `code_intelligence/` and cross-module `tests/` contain **no tests** (README only).
- No dedicated unit tests for `db.py`, `ingestion/loader.py`, `embeddings/pipeline.py`,
  `reranking/cross_encoder.py`, or the individual retriever modules — they are covered indirectly
  (or not at all) at present.
- The 5 Postgres-backed retrieval tests only run in an environment with a live database, so the
  source filter, soft-delete exclusion and chunk queries are exercised **only** there.
- The frontend build spec requires `SubmitBugPage.test.tsx` and `ReportPage.test.tsx`; neither
  exists yet (2 of 4 spec'd test files).
- `database/tests` is outside `[tool.pytest.ini_options].testpaths`, so a bare `pytest` skips it.
- The root `README.md` status table is stale (still says "Scaffolded/Planned") — this guide
  reflects reality; the README is worth updating before submission.

---

## 17. How to run it

### 17.1 Prerequisites

Python 3.11+ (3.12 tested), Node 20+, Docker Desktop (for PostgreSQL / the full stack),
optional OpenRouter API key (free tier) for real LLM planning.

### 17.2 Local (PostgreSQL in Docker, app on the host)

```powershell
# from the repository root
Copy-Item .env.example .env
docker compose up -d postgres

.venv\Scripts\python.exe -m pip install -e ".[db,dev]"   # add "ml" for real embeddings
.venv\Scripts\python.exe scripts\migrate.py               # apply migrations (existing volume)
.venv\Scripts\python.exe scripts\load_seeds.py            # index the default seed corpus
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5173
```

### 17.3 Without PostgreSQL (in-memory mode)

Useful when Docker is unavailable — investigations live in memory for the process lifetime and
retrieval returns **no** history (honestly) instead of failing:

```powershell
$env:INVESTIGATION_REPOSITORY = "memory"
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

### 17.4 Full stack with Docker

```powershell
docker compose build     # backend + frontend images
docker compose up        # postgres + backend + frontend (backend migrates on start)
```

Enable real vector search (larger image, installs torch + sentence-transformers):

```powershell
docker compose build backend --build-arg INSTALL_ML=true
```

One-shot operations reuse the backend image:

```powershell
docker compose run --rm backend python scripts/migrate.py
docker compose run --rm backend python scripts/load_seeds.py
docker compose run --rm backend python scripts/sync_confluence.py --spaces ENG
```

> ⚠️ A freshly built stack ships the **schema but no documents** — search returns `[]` until you
> load a corpus. Run `load_seeds.py` first. (Also: the Docker images were **not built** in this
> environment because the Docker daemon was unavailable; only `docker compose config` was
> validated.)

### 17.5 Service URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API base | http://localhost:8000/api/v1 |
| Health | http://localhost:8000/api/v1/health |
| Swagger / OpenAPI | http://localhost:8000/docs |

---

## 18. Configuration reference

Copied from `.env.example`. All keys map case-insensitively to the settings models.

| Group | Keys (defaults) |
|---|---|
| **App** | `APP_ENV`, `APP_HOST=0.0.0.0`, `APP_PORT=8000`, `API_V1_PREFIX=/api/v1`, `LOG_LEVEL=INFO` |
| **Database** | `DATABASE_URL=postgresql+psycopg://buglens:…@localhost:5432/buglens`, `INVESTIGATION_REPOSITORY=postgres` (or `memory`) |
| **CORS** | `CORS_ALLOW_ORIGINS=http://localhost:5173` |
| **LLM** | `LLM_PROVIDER=heuristic` (`openrouter`/`ollama`), `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `LLM_TIMEOUT_SECONDS=30` |
| **Embeddings** | `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2`, `EMBEDDING_DIM=384`, `RETRIEVAL_EMBEDDINGS_ENABLED=true`, `EMBEDDING_BATCH_SIZE=32`, `EMBEDDING_MAX_RETRIES=3`, `EMBEDDING_RETRY_BACKOFF_SECONDS=0.5`, `EMBEDDING_TIMEOUT_SECONDS=60`, `INSTALL_ML=false` |
| **Retrieval** | `RETRIEVAL_TOP_K=10`, `RRF_K=60`, `RETRIEVAL_MIN_SCORE=0.01`, `RETRIEVAL_CANDIDATE_LIMIT=50`, `RETRIEVAL_WEIGHT_VECTOR/KEYWORD/FUZZY=1.0`, `RETRIEVAL_CHUNK_SIZE=800`, `RETRIEVAL_STORE_CHUNKS=true` |
| **Reranker** | `RERANKER_ENABLED=false`, `RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2`, `RERANKER_MAX_CANDIDATES=20`, `RERANKER_FALLBACK_ENABLED=true` |
| **Confluence** | `CONFLUENCE_BASE_URL`, `CONFLUENCE_EMAIL`, `CONFLUENCE_API_TOKEN`, `CONFLUENCE_SPACES`, `CONFLUENCE_CQL`, `CONFLUENCE_SYNC_ENABLED=false`, `CONFLUENCE_PAGE_LIMIT=25`, `CONFLUENCE_REQUEST_TIMEOUT=30`, `CONFLUENCE_MAX_RETRIES=3`, `CONFLUENCE_VERIFY_SSL=true` |
| **Jira / GitHub** | `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_WEBHOOK_SECRET`, `GITHUB_TOKEN`, `GITHUB_WEBHOOK_SECRET`, `GITHUB_DEFAULT_REPO` |
| **Frontend** | `VITE_API_BASE_URL=http://localhost:8000/api/v1` |

---

## 19. Repository map

```
BugLens/
├── README.md                     # project overview (status table is stale — see §16.3)
├── RUN.md                        # how to run (kept current)
├── PROJECT_GUIDE.md              # ← this document
├── BugLens_Complete_Project_Context.md   # original project brief / spec
├── pyproject.toml                # single root install; extras db/ml/ai/dev; ruff + pytest config
├── docker-compose.yml            # postgres + backend + frontend
├── .env.example                  # every setting
├── docker/                       # backend.Dockerfile, frontend.Dockerfile (sandbox planned)
├── frontend/                     # React + Vite + TS UI (11 pages)
├── backend/                      # FastAPI app (api/ services/ repositories/ core/ dependencies/)
├── ai/                           # planner workflow, LLM providers, prompts
├── retrieval/                    # hybrid_search/ embeddings/ indexing/ ingest/ reranking/
│                                 #   integrations/{confluence,jira,github}/ webhooks/ db.py models.py
├── code_intelligence/            # ⚠️ README-only (planned: localisation + test runner)
├── database/                     # schema.sql, migrations/, seeds/, tests/
├── shared/                       # api_contracts/ enums/ errors/ (the contract layer)
├── scripts/                      # migrate.py, load_seeds.py, sync_confluence.py,
│                                 #   evaluate_retrieval.py, generate_bugs.py, import_external.py
├── data/                         # processed corpus, eval pairs, sample log
├── sample_repo/                  # ⚠️ empty (target for code intelligence)
└── tests/                        # ⚠️ README-only (planned cross-module/e2e)
```

---

## 20. Presentation playbook

### 20.1 The 5-minute demo script

1. **Frame the problem (30 s).** "Bug investigation is fragmented: history is buried, reports
   don't name code, and LLMs sound right while being wrong."
2. **Show the pitch (15 s).** "BugLens turns a bug report into an **evidence-backed**
   investigation — and abstains honestly when the evidence isn't there."
3. **Submit a bug (45 s).** Open `http://localhost:5173/submit`, fill the sample, click submit.
   Point out the client-side validation mirroring the API rules.
4. **Show the investigation page (30 s).** Steps, status badge, commit/repo.
5. **Open the report (60 s).** Walk the sections: **facts / hypotheses / unknowns**, then
   **history matches** (point at the similarity bar, the `Synthetic` tag, and the source), then
   **limitations**.
6. **Explain the retrieval (90 s).** "Three retrievers — vector, keyword, fuzzy — run in
   parallel; each failure is isolated and reported; results are fused with **weighted RRF**,
   filtered by score, optionally reranked; and the report tells you exactly which methods ran
   and which source was unavailable."
7. **Land the principle (30 s).** "Code localisation and test execution aren't wired yet — and
   the report says so in `limitations` instead of inventing an answer. That honesty is the
   product."

### 20.2 Talking points by module

- **Retrieval** — the centrepiece. Weighted RRF, source-aware filters, section-level chunks,
  reranker modes, and *diagnostics that become reader-facing caveats*.
- **Database** — one PostgreSQL with pgvector + `tsvector` + `pg_trgm`; three search
  capabilities, one store; ivfflat + GIN indexes; a single searchable `indexed_documents` table
  with source-aware metadata.
- **AI layer** — deterministic by default, LLM optional, and the LLM can *never* fail a
  request; prompt-injection guarded.
- **Contracts (`shared/`)** — one source of truth for types/enums/errors; a documented rule that
  nobody changes a field silently.
- **Frontend** — thin client; polling status; evidence cards with synthetic tagging.
- **Process** — 4 members, one module each, ADRs, migrations, one error envelope.

### 20.3 Anticipated questions & suggested answers

| Question | Answer |
|---|---|
| *"Does it actually use AI?"* | Yes — an LLM planner is implemented (OpenRouter/Ollama) but **off by default**; the deterministic heuristic planner is the default so the demo is reliable offline. The LLM only proposes hypotheses and steps; it never decides a verdict. |
| *"What if there's no similar past bug?"* | Retrieval returns an empty list, the report says the history search found nothing, and the plan proceeds on current-code investigation. That's demo case #2. |
| *"How do you stop it from lying?"* | Facts/hypotheses/unknowns separation, similarity-is-not-proof, retrieval diagnostics, prompt-injection guards, and honest empty results. |
| *"Is the semantic search real?"* | Yes — pgvector with local sentence-transformers, with a deterministic TF-IDF fallback that is *labelled* as a fallback rather than presented as neural search. |
| *"What about running arbitrary code?"* | Not yet. The design is an allow-list of permitted pytest invocations in an isolated sandbox, and it's marked planned. We refuse to fake test results. |
| *"Is this production-ready?"* | It's a research-engineering prototype. The intake→retrieval→plan→report slice is tested; code intelligence and sandboxed execution are the next milestones. |
| *"How is it evaluated?"* | A fixed set of 35 labelled pairs measured with Recall@10 / MRR / Precision@10 against the retrieval layer (1.000 / 0.957 / 1.000 on the recorded run). |
| *"Why PostgreSQL and not separate vector/keyword databases?"* | `pgvector`, `tsvector` and `pg_trgm` are **capabilities of one PostgreSQL**, not three databases — fewer moving parts, one transaction, one backup. |

### 20.4 Thirty-second and ten-second versions

- **30 s:** "BugLens takes a bug report and produces an evidence-backed investigation. It
  retrieves similar past defects from Jira, Confluence, GitHub and RCAs using hybrid search,
  localises likely code, generates a plan with hypotheses and steps, and produces a report that
  separates facts from guesses — keeping a human in control. When evidence is missing it says
  so."
- **10 s:** "Turns a bug report into an evidence-backed investigation — and abstains honestly."

---

## 21. Known limitations & roadmap

**Limitations (be upfront):**

- Code localisation and controlled test execution are **not implemented**; the report shows
  empty `code_locations`/`test_runs` plus a stated limitation.
- LLM planning is **off by default** and only exercised against a live provider manually.
- Docker images were **not built** in the development environment (daemon unavailable).
- Five DB-backed retrieval tests and the source-filter/soft-delete/chunk SQL paths run **only**
  with a live PostgreSQL.
- Chrome-devtools-style UI polish: five frontend pages are static placeholders.
- Root `README.md` status table is stale.

**Roadmap (in dependency order):**

1. Populate `sample_repo/` and implement `code_intelligence` localisation → real
   `code_locations`.
2. Implement the allow-listed, sandboxed `pytest` runner → real `test_runs`.
3. Add cross-module/end-to-end tests under `tests/`.
4. Add the `docker/sandbox.Dockerfile` and wire the test sandbox.
5. Move the investigation slice to background execution with `RUNNING`/`COMPLETED` step
   transitions (and optionally LangGraph for statefulness).
6. Wire real Confluence/Jira/GitHub ingestion into the demo data path.
7. Add the deterministic verification layer (`decide(facts, policy)`) and candidate-patch flow.

---

## 22. Glossary

| Term | Meaning |
|---|---|
| **Hybrid retrieval** | Combining several retrieval methods (vector, keyword, fuzzy) into one ranked list. |
| **RRF (Reciprocal Rank Fusion)** | Merging ranked lists by rank: `Σ weight_r / (k + rank_r)`. Robust when scores aren't comparable. |
| **Weighted RRF** | RRF where each retriever's contribution can be weighted (`1.0` default each). |
| **Reranker** | A second-stage model that reorders the fused candidates; optional here. |
| **pgvector** | PostgreSQL extension adding a `vector` type and cosine/L2/inner-product operators. |
| **`tsvector` / full-text search** | PostgreSQL's built-in keyword search over a generated `tsv` column. |
| **`pg_trgm`** | PostgreSQL trigram extension powering fuzzy string similarity. |
| **sentence-transformers** | Local model library producing embeddings; the `ml` extra. |
| **Embedding** | A fixed-length numeric vector representing text meaning (here 384-dim), enabling semantic search. |
| **TF-IDF fallback** | A deterministic lexical scoring path used when embeddings are unavailable. |
| **Chunking** | Splitting long documents into sections so semantic search can match the relevant part. |
| **Diagnostics** | The `RetrievalDiagnostics` block reporting which methods ran, which sources were unavailable, and whether any stage failed. |
| **Synthetic data** | Seeded demo data clearly tagged (`synthetic=true`) so it is never mistaken for real history. |
| **Heuristic planner** | The deterministic, offline planner used by default. |
| **Prompt injection** | Malicious instructions hidden in untrusted content; guarded by treating all external text as data. |
| **Abstention** | Deliberately reporting "insufficient evidence" instead of inventing a root cause. |
| **Provenance** | The link from a claim back to its source record/document. |
| **`INSTALL_ML`** | Build/runtime switch that installs torch + sentence-transformers for real vector search. |

---

*End of guide. For the original brief see `BugLens_Complete_Project_Context.md`; for
contracts see `docs/api/API_CONTRACTS.md`; for the data model see
`docs/database/DATABASE_DESIGN.md`; for run instructions see `RUN.md`.*
