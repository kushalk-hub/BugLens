# scripts/

Developer utility scripts — one-off helpers that are **not** part of any module's runtime.

## Purpose

Automate local setup and maintenance tasks so every developer can reproduce the same environment.

## Suggested scripts

| Script | Purpose |
|---|---|
| `generate_rcas.py` | Generate synthetic RCA pages tied to real `sample_repo` files/symbols. |
| `load_seeds.py` | Load seed data into PostgreSQL after `schema.sql` is applied. |
| `init_db.py` | Apply `schema.sql` to a fresh database. |
| `check_env.py` | Validate required environment variables are set. |

## Rules

- Scripts are idempotent where possible.
- Never store secrets in a script; read from the environment.
- Not for business logic — put that in the owning module.

Owner: shared (proposed by any member; reviewed before merge).
