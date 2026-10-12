# database/migrations

Incremental schema changes for **existing** databases. Fresh installs use
[`../schema.sql`](../schema.sql) directly.

## Naming

```
0001_baseline.sql
0002_add_candidate_patches.sql
0003_add_retrieval_run_log.sql
```

- Zero-padded, increasing number.
- The number is never reused. Committed migrations are never edited.
- Optionally add a matching `000N_<name>.down.sql` for rollback.

## What a migration contains

- The forward change (DDL) only.
- `IF NOT EXISTS` / idempotent guards where practical.
- A header comment: what, why, and any backfill note.

## Apply

```bash
psql "$DATABASE_URL" -f database/migrations/0002_add_candidate_patches.sql
```

## Apply in Docker

```bash
docker compose exec -T postgres psql -U buglens -d buglens \
  -f /dev/stdin < database/migrations/0002_add_candidate_patches.sql
```

## Rules

- Additive changes preferred (new nullable column, new table, new index).
- Destructive changes (drop/rename) require team sign-off and a backfill plan.
- If a migration adds/removes an API-visible field, update `shared/` and
  `docs/api/API_CONTRACTS.md` in the same PR.
