# database/ — PostgreSQL schema, migrations & seeds

Status: **Implemented**. `schema.sql` defines all 10 tables, extensions and indexes, and is applied
automatically by `docker-compose.yml` on a fresh database.

> **Runtime (ADR-0007):** retrieval and storage run on **PostgreSQL 16 + pgvector** (extensions
> `vector` and `pg_trgm`). `schema.sql` is the single authoritative schema; there is no SQLite adaptor
> for retrieval. See [docs/decisions/0007-embeddings-pgvector.md](../docs/decisions/0007-embeddings-pgvector.md).

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder is the primary home for the one(s) marked for
Member 3. Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 3, `database/` half):** the **storage foundation of Workstream 2** — the
PostgreSQL + pgvector schema, migrations, and seeds that power retrieval and the demo dataset.

## A. Purpose

Defines the persistent data model for BugLens: investigations, bug reports, historical documents,
retrieved references, code evidence, hypotheses, test runs, webhook events, and review decisions.
It is the shared storage contract between retrieval, the backend, and code intelligence.

## B. Responsibilities

- Own `schema.sql` (fresh-install definition) and the migration sequence.
- Enable `pgvector`, `pg_trgm`, and `tsvector` for retrieval.
- Define constraints and indexes that keep data honest.
- Provide seed data (synthetic RCAs) for local development and the demo.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `migrations/` | Numbered incremental SQL changes (`0002_...`); see `migrations/README.md`. |
| `seeds/` | Synthetic/demo data loaders; see `seeds/README.md`. |
| `tests/` | Static schema checks (table presence, enum alignment, no secret columns). |
| `schema.sql` | Full schema for a fresh database. |

## D. Files to create

Already present: `schema.sql`, `migrations/0001_baseline.sql`, `seeds/001_example_synthetic_rca.sql`,
`seeds/seed_documents.json`, `tests/test_schema.py`.

Tables (all defined in `schema.sql`; see `docs/database/DATABASE_DESIGN.md`): `investigations`,
`bug_reports`, `indexed_documents`, `document_chunks`, `source_references`, `code_evidence`,
`investigation_hypotheses`, `test_runs`, `webhook_events`, `review_decisions`.

`seeds/seed_documents.json` is loaded into `indexed_documents` by `scripts/load_seeds.py` (owned by
`retrieval/`).

## E. Inputs

- Applying `schema.sql` / migrations to a PostgreSQL 16 instance.
- Seed loads (SQL or a loader script).

## F. Outputs

- A ready-to-use schema that retrieval and the backend read/write.

## G. Module interfaces

- **Consumed by:** `retrieval/` (documents, references), `backend/` (investigations, reports),
  `code_intelligence/` (evidence, test runs).
- Cross-module data shapes are still governed by `shared/api_contracts/`, not raw tables.

## H. Dependencies

- PostgreSQL 16 (`pgvector/pgvector:pg16`), extensions `vector` and `pg_trgm`.
- No ORM autogeneration; schema is authored as explicit SQL.

## I. Testing responsibilities

- Every expected table is declared.
- Enum CHECK constraints match `shared/enums/status.py`.
- No secret-like columns exist.
- Migration strategy documented and reproducible from a clean database.

## J. Do not implement here

- No retrieval logic, scoring, or embeddings (that is `retrieval/`).
- No API routes or report rendering (that is `backend/`).
- No stored procedures that encode business rules.

## K. Team ownership

- **Primary owner:** Member 3 (Retrieval, Database & Integrations).
- **Collaborators:** Member 2 (backend persists/reads), Member 4 (test/code evidence rows).
- Schema changes require peer review and a docs update.

Full design: [`../docs/database/DATABASE_DESIGN.md`](../docs/database/DATABASE_DESIGN.md).
