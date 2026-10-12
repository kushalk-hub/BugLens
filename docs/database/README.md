# docs/database

Database design documentation and the **schema-coordination rules**.

## Contents

| File | What it is |
|---|---|
| [DATABASE_DESIGN.md](DATABASE_DESIGN.md) | Tables, columns, keys, constraints, indexes, relationships, migration strategy |

The executable schema lives in [`../../database/schema.sql`](../../database/schema.sql).

## Responsibilities

- Document every table's purpose, columns, keys, constraints, and indexes.
- Keep the design in sync with the migration sequence and the API models.
- Explain any table deferred to a later phase.

## Coordination rule

> Schema changes require coordination. **Member 3 owns the schema**, but no column/table/enum change
> lands without:
> 1. a new migration file in `database/migrations/`,
> 2. an update to `DATABASE_DESIGN.md`, and
> 3. a notice to any member whose module reads/writes the affected table.

## Relationship to the API

Database rows are **not** the API contract. Modules always exchange `shared/api_contracts` models.
Enum values in CHECK constraints must match [`../../shared/enums/status.py`](../../shared/enums/status.py).

## Validation

Static checks live in [`../../database/tests/test_schema.py`](../../database/tests/test_schema.py).
