"""Bring the database schema up to date (idempotent).

Fresh database (no ``investigations`` table)::
    apply database/schema.sql, then mark every migration in
    database/migrations/ as already applied (schema.sql already contains them).

Existing database::
    apply each migration that has not been recorded in ``schema_migrations``.

Every migration file must itself be safe to re-run (``IF NOT EXISTS`` guards),
so a partially applied run converges instead of failing.

Usage::

    python scripts/migrate.py            # apply what is pending
    python scripts/migrate.py --check    # report only; exit 1 if anything is pending
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

from retrieval.db import connect

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "database" / "schema.sql"
MIGRATIONS_DIR = REPO_ROOT / "database" / "migrations"

_TRACKING_TABLE = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    filename   text PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
)
"""


def _has_baseline(conn: psycopg.Connection) -> bool:
    row = conn.execute("SELECT to_regclass('public.investigations')").fetchone()
    return bool(row and row[0])


def _applied(conn: psycopg.Connection, *, create_tracking: bool = True) -> set[str]:
    if create_tracking:
        conn.execute(_TRACKING_TABLE)
        conn.commit()
    else:
        # `--check` must be safe against a shared/remote database. Do not create
        # the migration ledger just to inspect it; without one, all migrations
        # are reported as pending and an owner can decide how to proceed.
        exists = conn.execute("SELECT to_regclass('public.schema_migrations')").fetchone()
        if not exists or not exists[0]:
            return set()
    rows = conn.execute("SELECT filename FROM schema_migrations").fetchall()
    return {row[0] for row in rows}


def _record(conn: psycopg.Connection, filename: str) -> None:
    conn.execute(
        "INSERT INTO schema_migrations (filename) VALUES (%s) "
        "ON CONFLICT (filename) DO NOTHING",
        (filename,),
    )
    conn.commit()


def migration_files() -> list[Path]:
    return sorted(MIGRATIONS_DIR.glob("*.sql"))


def migrate(conn: psycopg.Connection, *, check: bool = False) -> list[str]:
    """Apply what is pending and return the steps performed (or pending)."""

    performed: list[str] = []
    if not _has_baseline(conn):
        if check:
            return ["database/schema.sql"]
        conn.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
        performed.append("database/schema.sql")
        # schema.sql already contains every committed migration's effect.
        for path in migration_files():
            _record(conn, path.name)
        return performed

    applied = _applied(conn, create_tracking=not check)
    for path in migration_files():
        if path.name in applied:
            continue
        if check:
            performed.append(f"database/migrations/{path.name}")
            continue
        conn.execute(path.read_text(encoding="utf-8"))
        _record(conn, path.name)
        performed.append(f"database/migrations/{path.name}")
    return performed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply BugLens database migrations.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="report pending changes without applying them (exit 1 when pending)",
    )
    args = parser.parse_args(argv)

    with connect() as conn:
        pending = migrate(conn, check=args.check)

    if not pending:
        print("Database schema is up to date.")
        return 0
    if args.check:
        print("Pending schema changes:")
        print("\n".join(f"  - {item}" for item in pending))
        return 1
    print("Applied:")
    print("\n".join(f"  - {item}" for item in pending))
    return 0


if __name__ == "__main__":
    sys.exit(main())
