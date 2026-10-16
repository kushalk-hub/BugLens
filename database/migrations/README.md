# database/migrations

Incremental schema changes for **existing** databases. Fresh installs use
[`../schema.sql`](../schema.sql) directly.

## Naming

```
0001_baseline.sql
0002_investigation_plans.sql
0003_searchable_document_model.sql
0004_investigation_retrieval.sql
```

- Zero-padded, increasing number.
- The number is never reused. Committed migrations are never edited.
- Optionally add a matching `000N_<name>.down.sql` for rollback.

## What a migration contains

- The forward change (DDL) only.
- `IF NOT EXISTS` / idempotent guards where practical.
- A header comment: what, why, and any backfill note.

## Apply

Preferred — the runner applies every pending migration in order and records each
one in `schema_migrations` (so a partially applied run resumes instead of
rewriting history). A fresh database (no `investigations` table) gets
`../schema.sql` instead, which already contains every committed migration:

```bash
python scripts/migrate.py           # apply what is pending
python scripts/migrate.py --check   # report only; exit 1 when pending
```

Single file, by hand:

```bash
psql "$DATABASE_URL" -f database/migrations/0002_investigation_plans.sql
```

## Apply in Docker

The backend container runs the runner on start. To do it on demand:

```bash
docker compose run --rm backend python scripts/migrate.py
```

## Rules

- Additive changes preferred (new nullable column, new table, new index).
- Destructive changes (drop/rename) require team sign-off and a backfill plan.
- If a migration adds/removes an API-visible field, update `shared/` and
  `docs/api/API_CONTRACTS.md` in the same PR.
