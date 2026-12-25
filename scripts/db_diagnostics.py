"""Database diagnostics for BugLens.

Read-only. Prints a health report of the retrieval index so an operator can see,
at a glance, whether the schema is migrated, the vectors are present, and what
the index actually contains — without trusting a UI or a log line.

Usage::

    python scripts/db_diagnostics.py
    python scripts/db_diagnostics.py --json

Exit codes: ``0`` healthy, ``1`` a required table is missing or the database is
unreachable, ``2`` the report printed but something looks wrong (e.g. documents
without vectors while embeddings are enabled).
"""

from __future__ import annotations

import argparse
import json
import sys

from retrieval.db import connect, get_dsn
from retrieval.embeddings.embed import embeddings_enabled

REQUIRED_TABLES = (
    "investigations",
    "bug_reports",
    "indexed_documents",
    "document_chunks",
    "source_references",
    "embedding_runs",
    "schema_migrations",
)


def _scalar(conn, sql: str, params: tuple = ()) -> int:
    row = conn.execute(sql, params).fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def collect(conn) -> dict[str, object]:
    version = conn.execute("SHOW server_version").fetchone()[0]
    try:
        vector_version = conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
        vector_version = vector_version[0] if vector_version else None
    except Exception:  # noqa: BLE001 - extension introspection must not crash the report
        vector_version = None

    tables = {
        name: conn.execute("SELECT to_regclass(%s) IS NOT NULL", (f"public.{name}",)).fetchone()[0]
        for name in REQUIRED_TABLES
    }

    migrations = [
        row[0]
        for row in conn.execute(
            "SELECT filename FROM schema_migrations ORDER BY filename"
        ).fetchall()
    ]

    by_source = {
        row[0]: int(row[1])
        for row in conn.execute(
            "SELECT source_type, count(*) FROM indexed_documents "
            "GROUP BY source_type ORDER BY 2 DESC"
        ).fetchall()
    }
    by_status = {
        row[0]: int(row[1])
        for row in conn.execute(
            "SELECT embedding_status, count(*) FROM indexed_documents "
            "GROUP BY embedding_status ORDER BY 2 DESC"
        ).fetchall()
    }

    return {
        "dsn": get_dsn(),
        "server_version": version,
        "pgvector_version": vector_version,
        "migrations": migrations,
        "tables": tables,
        "indexed_documents": {
            "total": _scalar(conn, "SELECT count(*) FROM indexed_documents"),
            "embedded": _scalar(
                conn, "SELECT count(*) FROM indexed_documents WHERE embedding IS NOT NULL"
            ),
            "missing_embedding": _scalar(
                conn, "SELECT count(*) FROM indexed_documents WHERE embedding IS NULL"
            ),
            "by_source_type": by_source,
            "by_embedding_status": by_status,
        },
        "document_chunks": {
            "total": _scalar(conn, "SELECT count(*) FROM document_chunks"),
            "embedded": _scalar(
                conn, "SELECT count(*) FROM document_chunks WHERE embedding IS NOT NULL"
            ),
            "missing_embedding": _scalar(
                conn, "SELECT count(*) FROM document_chunks WHERE embedding IS NULL"
            ),
        },
        "investigations": _scalar(conn, "SELECT count(*) FROM investigations"),
        "embedding_runs": [
            {
                "id": str(row[0]),
                "model": row[1],
                "status": row[2],
                "seen": row[3],
                "embedded": row[4],
                "failed": row[5],
                "started_at": row[6].isoformat() if row[6] else None,
                "finished_at": row[7].isoformat() if row[7] else None,
            }
            for row in conn.execute(
                "SELECT id, model, status, documents_seen, documents_embedded, "
                "documents_failed, started_at, finished_at "
                "FROM embedding_runs ORDER BY started_at DESC LIMIT 5"
            ).fetchall()
        ],
    }


def _issues(report: dict[str, object]) -> list[str]:
    problems: list[str] = []
    missing = [name for name, present in report["tables"].items() if not present]  # type: ignore[union-attr]
    if missing:
        problems.append(f"missing tables: {', '.join(missing)}")
    if report["pgvector_version"] is None:
        problems.append("the 'vector' (pgvector) extension is not installed")
    docs = report["indexed_documents"]
    if embeddings_enabled() and docs["missing_embedding"]:  # type: ignore[index]
        problems.append(
            f"{docs['missing_embedding']} documents have no embedding while embeddings are enabled"
        )
    return problems


def render(report: dict[str, object], problems: list[str]) -> str:
    lines = [
        "BugLens database diagnostics",
        f"  dsn              : {report['dsn']}",
        f"  server           : {report['server_version']}",
        f"  pgvector         : {report['pgvector_version'] or 'not installed'}",
        f"  migrations       : {', '.join(report['migrations']) or 'none'}",  # type: ignore[arg-type]
        "",
        "  indexed_documents",
        f"    total          : {report['indexed_documents']['total']}",  # type: ignore[index]
        f"    embedded       : {report['indexed_documents']['embedded']}",  # type: ignore[index]
        f"    missing vector : {report['indexed_documents']['missing_embedding']}",  # type: ignore[index]
    ]
    for source, count in report["indexed_documents"]["by_source_type"].items():  # type: ignore[index]
        lines.append(f"      {source:<16}: {count}")
    lines.append("  document_chunks")
    lines.append(f"    total          : {report['document_chunks']['total']}")  # type: ignore[index]
    lines.append(f"    embedded       : {report['document_chunks']['embedded']}")  # type: ignore[index]
    lines.append(f"    missing vector : {report['document_chunks']['missing_embedding']}")  # type: ignore[index]
    lines.append(f"  investigations   : {report['investigations']}")
    lines.append("  recent embedding runs:")
    runs = report["embedding_runs"]
    if runs:  # type: ignore[truthy-bool]
        for run in runs:  # type: ignore[union-attr]
            lines.append(
                f"    {run['status']:<9} {run['model']} "
                f"seen={run['seen']} embedded={run['embedded']} failed={run['failed']} "
                f"({run['started_at']})"
            )
    else:
        lines.append("    (none)")
    lines.append("")
    status = "PROBLEMS\n  - " + "\n  - ".join(problems) if problems else "OK"
    lines.append(f"  status           : {status}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report BugLens index health.")
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    args = parser.parse_args(argv)

    try:
        with connect() as conn:
            report = collect(conn)
    except Exception as exc:  # noqa: BLE001 - the whole point is to report the failure clearly
        print(f"could not inspect the database: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    problems = _issues(report)

    if args.json:
        print(json.dumps({"report": report, "problems": problems}, indent=2, default=str))
    else:
        print(render(report, problems))

    if any(name for name, present in report["tables"].items() if not present):
        return 1
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
