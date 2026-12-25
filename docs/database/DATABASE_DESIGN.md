# BugLens — Database Design

> **Status:** Scaffolded. `database/schema.sql` exists but is a first design. Apply it via Docker
> Compose or `psql` for local development.

- **Engine:** PostgreSQL 16 (image `pgvector/pgvector:pg16`)
- **Extensions:** `vector` (pgvector), `pg_trgm` (fuzzy), native `tsvector` (full-text)
- **Identifiers:** `uuid` (v4), generated with `gen_random_uuid()` (pgcrypto is built into PG16)
- **Timestamps:** `timestamptz`, default `now()`
- **Migrations:** numbered SQL files in `database/migrations/` (see §6)

ER diagram: [`../architecture/database_er.mmd`](../architecture/database_er.mmd).

---

## 1. Design notes

- **One database, three search capabilities.** pgvector, `tsvector`, and `pg_trgm` are features of
  the same PostgreSQL instance — not three databases.
- **pgvector only where needed.** Embeddings are stored on `indexed_documents` (document level) and
  `document_chunks` (chunk level). No other table carries a vector.
- **Untrusted text is stored, never executed.** Document bodies and webhook payloads are data.
- **No secrets.** No API keys or tokens are ever stored in the schema.
- **Keep it small.** Ten tables cover the MVP. Deferred tables are listed in §5.

---

## 2. Tables

### 2.1 `investigations`

Central record. One bug → one investigation.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK, default `gen_random_uuid()` | |
| `status` | `text` | NOT NULL, default `'PENDING'`, CHECK in InvestigationStatus | |
| `verification_status` | `text` | NULL, CHECK in VerificationStatus | null until computed |
| `repo_url` | `text` | NULL | pinned repository |
| `commit_sha` | `text` | NULL | immutable commit for reproducibility |
| `run_error` | `text` | NULL | top-level error if `FAILED` |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |
| `updated_at` | `timestamptz` | NOT NULL, default `now()` | maintained by trigger |

**Indexes:** `idx_investigations_status (status)`, `idx_investigations_created_at (created_at DESC)`.
**Relationship:** parent of `bug_reports`, `source_references`, `code_evidence`,
`investigation_hypotheses`, `test_runs`, `review_decisions`.

---

### 2.2 `bug_reports`

The submitted bug text. 1:1 with `investigations`.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `investigation_id` | `uuid` | NOT NULL, FK → `investigations(id)` ON DELETE CASCADE, **UNIQUE** | enforces 1:1 |
| `title` | `text` | NOT NULL, `length(trim(title)) between 1 and 200` | |
| `description` | `text` | NOT NULL, length ≤ 10 000 | |
| `repro_steps` | `text` | NULL | ≤ 5 000 |
| `stack_trace` | `text` | NULL | ≤ 20 000 |
| `source` | `text` | NOT NULL, default `'MANUAL'`, CHECK in SourceType | |
| `jira_key` | `text` | NULL, CHECK pattern `^[A-Z][A-Z0-9]+-\d+$` | |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `idx_bug_reports_jira_key (jira_key)`.

---

### 2.3 `indexed_documents`

Historical knowledge: Jira issues, Confluence/RCA pages, PR descriptions, commit messages.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `source_type` | `text` | NOT NULL, CHECK in SourceType | |
| `external_id` | `text` | NOT NULL | e.g. `PAY-142`, PR number |
| `title` | `text` | NOT NULL | |
| `body` | `text` | NOT NULL | cleaned searchable text |
| `source_url` | `text` | NULL | provenance link |
| `affected_files` | `text[]` | NOT NULL, default `'{}'` | hints only |
| `synthetic` | `boolean` | NOT NULL, default `true` | demo data is synthetic |
| `content_hash` | `text` | NOT NULL | dedupe / idempotent re-index |
| `embedding` | `vector(384)` | NULL | `all-MiniLM-L6-v2` |
| `tsv` | `tsvector` | GENERATED ALWAYS AS (`to_tsvector('english', title || ' ' || body)`) STORED | |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:**
- `UNIQUE (source_type, external_id)`
- `idx_documents_tsv` GIN on `tsv`
- `idx_documents_title_trgm` GIN on `title gin_trgm_ops`
- `idx_documents_embedding` ivfflat (or hnsw) on `embedding vector_cosine_ops`

**Relationship:** parent of `document_chunks` and (optionally referenced by) `source_references`.

---

### 2.4 `document_chunks`

Optional section-level chunks for finer retrieval. Always keep the parent page as provenance.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `document_id` | `uuid` | NOT NULL, FK → `indexed_documents(id)` ON DELETE CASCADE | |
| `chunk_index` | `integer` | NOT NULL, ≥ 0 | ordering within the document |
| `content` | `text` | NOT NULL | |
| `embedding` | `vector(384)` | NULL | |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `UNIQUE (document_id, chunk_index)`; `idx_chunks_embedding` ivfflat on `embedding`.

---

### 2.5 `source_references`

Links a retrieved document to an investigation (with score + snippet). Provenance for the report.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `investigation_id` | `uuid` | NOT NULL, FK → `investigations(id)` ON DELETE CASCADE | |
| `document_id` | `uuid` | NULL, FK → `indexed_documents(id)` ON DELETE SET NULL | null if external-only |
| `source_type` | `text` | NOT NULL, CHECK in SourceType | |
| `external_id` | `text` | NULL | |
| `source_url` | `text` | NULL | |
| `snippet` | `text` | NOT NULL | excerpt shown in the report |
| `score` | `double precision` | NOT NULL | RRF/final rank score |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `idx_source_refs_investigation (investigation_id)`.

---

### 2.6 `code_evidence`

Candidate code locations identified by code intelligence.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `investigation_id` | `uuid` | NOT NULL, FK → `investigations(id)` ON DELETE CASCADE | |
| `file_path` | `text` | NOT NULL | relative to repo root |
| `symbol` | `text` | NULL | function/class name |
| `start_line` | `integer` | NULL, ≥ 1 | |
| `end_line` | `integer` | NULL, ≥ start_line | |
| `reason` | `text` | NOT NULL | why it was selected (never "root cause") |
| `commit_sha` | `text` | NOT NULL | |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `idx_code_evidence_investigation (investigation_id)`.

---

### 2.7 `investigation_hypotheses`

Ranked hypotheses, always labelled as hypotheses.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `investigation_id` | `uuid` | NOT NULL, FK → `investigations(id)` ON DELETE CASCADE | |
| `statement` | `text` | NOT NULL | |
| `status` | `text` | NOT NULL, default `'PROPOSED'`, CHECK in HypothesisStatus | |
| `confidence` | `double precision` | NULL, `between 0 and 1` | |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `idx_hypotheses_investigation (investigation_id)`.

---

### 2.8 `test_runs`

Captured, real test executions. Never fabricated.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `investigation_id` | `uuid` | NOT NULL, FK → `investigations(id)` ON DELETE CASCADE | |
| `command` | `text` | NOT NULL | allow-listed command actually run |
| `commit_sha` | `text` | NOT NULL | |
| `outcome` | `text` | NOT NULL, CHECK in TestOutcome | |
| `exit_code` | `integer` | NULL | |
| `passed` | `integer` | NULL, ≥ 0 | |
| `failed` | `integer` | NULL, ≥ 0 | |
| `skipped` | `integer` | NULL, ≥ 0 | |
| `duration_ms` | `integer` | NULL, ≥ 0 | |
| `stdout` | `text` | NULL | may be truncated |
| `stderr` | `text` | NULL | |
| `error` | `text` | NULL | set when the runner itself failed |
| `started_at` | `timestamptz` | NULL | |
| `finished_at` | `timestamptz` | NULL | |

**Indexes:** `idx_test_runs_investigation (investigation_id)`.

---

### 2.9 `webhook_events`

Raw, untrusted webhook deliveries with dedupe.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `provider` | `text` | NOT NULL, CHECK in WebhookProvider | `JIRA` / `GITHUB` |
| `external_event_id` | `text` | NOT NULL | idempotency key |
| `event_type` | `text` | NULL | e.g. `jira:issue_created`, `issues` |
| `payload` | `jsonb` | NOT NULL | stored verbatim |
| `signature_valid` | `boolean` | NOT NULL, default `false` | |
| `processed` | `boolean` | NOT NULL, default `false` | |
| `received_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `UNIQUE (provider, external_event_id)`; `idx_webhook_processed (processed)`.

---

### 2.10 `review_decisions`

Human decisions. Append-only history.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `investigation_id` | `uuid` | NOT NULL, FK → `investigations(id)` ON DELETE CASCADE | |
| `decision` | `text` | NOT NULL, CHECK in ReviewDecision | |
| `reviewer` | `text` | NOT NULL | |
| `comment` | `text` | NULL | |
| `created_at` | `timestamptz` | NOT NULL, default `now()` | |

**Indexes:** `idx_review_decisions_investigation (investigation_id, created_at DESC)`.

---

### 2.11 `investigation_plans`

The plan snapshot shown in the report: one row per investigation (1:1). Holds the
facts, hypotheses, lifecycle steps and unknowns, plus the provenance needed to
say where each part came from.

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `investigation_id` | `uuid` | PK, FK → `investigations(id)` ON DELETE CASCADE | |
| `facts` | `jsonb` | NOT NULL, default `'[]'` | strings |
| `hypotheses` | `jsonb` | NOT NULL, default `'[]'` | `[{statement, status, confidence}]` |
| `steps` | `jsonb` | NOT NULL, default `'[]'` | lifecycle stages: `[{key, name, status, summary, started_at, finished_at, error}]` |
| `unknowns` | `jsonb` | NOT NULL, default `'[]'` | strings |
| `source` | `text` | NOT NULL, default `'heuristic'`, CHECK IN (`heuristic`,`llm`,`fallback`) | which planner produced the row |
| `retrieval` | `jsonb` | NULL | retrieval diagnostics: which retrievers ran, which source was unavailable, reranker kind. NULL = not recorded |
| `llm_calls` | `jsonb` | NOT NULL, default `'[]'` | one entry per LLM invocation, success **or** failure: `[{provider, model, latency_ms, prompt_tokens, completion_tokens, succeeded, error}]` |
| `created_at` / `updated_at` | `timestamptz` | NOT NULL, default `now()` | `updated_at` via trigger |

**Why `llm_calls` exists:** without it a report cannot distinguish model reasoning
from the deterministic template. An entry with `succeeded=false` carries the reason
the fallback was used (for example a timeout), which the report surfaces instead of
presenting template text as analysis. `'[]'` means "no LLM call was recorded" — for
example a record created before migration `0005` — never "the model said nothing".

Additive columns are declared both in the `CREATE TABLE` above and as
`ALTER TABLE ... ADD COLUMN IF NOT EXISTS` statements at the end of `schema.sql`,
so re-running the file converges for databases created earlier.

---

## 3. Entity relationships

```
investigations 1 ──── 1  bug_reports
investigations 1 ──── 1  investigation_plans
investigations 1 ──── N  source_references   N ──── 0..1 indexed_documents
investigations 1 ──── N  code_evidence
investigations 1 ──── N  investigation_hypotheses
investigations 1 ──── N  test_runs
investigations 1 ──── N  review_decisions
indexed_documents 1 ── N document_chunks
```

All child tables cascade-delete with their investigation, except `source_references.document_id`,
which uses `ON DELETE SET NULL` so provenance rows survive document reindexing.

---

## 4. Enum enforcement

Text columns are constrained with `CHECK` constraints that mirror `shared/enums/status.py`:

```sql
status text NOT NULL DEFAULT 'PENDING'
  CHECK (status IN ('PENDING','RUNNING','COMPLETED','BLOCKED','FAILED','NEEDS_REVIEW'))
```

This keeps the DB self-documenting without introducing PostgreSQL `ENUM` types (which are painful to
migrate). **If an enum changes, update the CHECK constraint via a migration and update the shared
enum in the same PR.**

---

## 5. Deferred tables (documented, not created yet)

| Table | Why deferred |
|---|---|
| `candidate_patches` | Patch proposal is post-MVP (needs diff storage + re-verification). |
| `retrieval_runs_log` | Useful for tuning RRF; logs today can live in stdout for the MVP. |
| `llm_calls` | ~~Token/latency accounting~~ — created as a column on `investigation_plans` (migration `0005`); a separate table is only needed when cross-investigation cost reporting lands. |
| `human_feedback_scores` | Evaluation metrics against ground truth; later phase. |
| `repo_index_state` | Per-commit indexing metadata; add when multi-repo support lands. |

---

## 6. Migration strategy

- **Source of truth:** `database/schema.sql` is the *current* full schema for a fresh install.
- **Changes:** add a numbered file `database/migrations/000N_description.sql` containing the
  forward change (and a `.down.sql` where practical). Do not edit committed migrations.
- **Apply locally:**

  ```bash
  psql "$DATABASE_URL" -f database/schema.sql            # fresh install
  psql "$DATABASE_URL" -f database/migrations/0002_*.sql # incremental
  ```

- **Docker Compose:** everything in `database/schema.sql` and `database/seeds/` runs automatically
  on first boot of an empty volume (`docker-entrypoint-initdb.d`). Migrations after the first boot
  are applied manually.
- **No ORM autogeneration.** Schema is authored as SQL so it stays explicit and reviewable.
- **Backwards compatibility:** additive changes (new nullable column, new table, new index) are
  preferred. Destructive changes require team sign-off and a backfill plan.

---

## 7. Seed data

`database/seeds/` holds:

- `001_extensions.sql` — ensures extensions exist (also in `schema.sql`).
- Synthetic RCA documents (Confluence-style) tied to the sample repo's real files/symbols.
- `ground_truth.json` goes in `data/` (not a table) and is used by evaluation scripts.

Every seeded document carries `synthetic = true` and is labelled in the UI.

---

## 8. Rules

1. Never store secrets, tokens, or raw credentials in any table.
2. Never store fabricated test output — `test_runs` rows must originate from a real execution.
3. `affected_files` and `code_evidence` are *hints*, not proof; the schema does not imply causation.
4. Add indexes for any column used in a `WHERE`/`JOIN` on the hot retrieval path.
5. Any schema change updates this document and `shared/` (if it affects an API model) in one PR.
