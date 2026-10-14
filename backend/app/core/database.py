"""PostgreSQL connectivity helpers shared by the backend."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

try:
    import psycopg
except ImportError:  # optional `db` extra not installed (demo/test envs)
    psycopg = None  # type: ignore[no-redef]

from backend.app.core.config import get_settings
from shared.errors import BugLensError, ErrorCode


@contextmanager
def connection(timeout: int = 5) -> Iterator[psycopg.Connection]:
    """Yield a new connection, closing it afterwards.

    ``timeout`` bounds the initial connection attempt so the API fails fast
    instead of hanging when PostgreSQL is unreachable.
    """

    if psycopg is None:
        raise BugLensError(
            ErrorCode.INTERNAL_ERROR,
            "PostgreSQL driver (psycopg) is not installed.",
        )
    conn = psycopg.connect(get_settings().sqlalchemy_dsn(), connect_timeout=timeout)
    try:
        yield conn
    finally:
        conn.close()


def is_reachable() -> bool:
    """Return whether the database answers a trivial query."""

    if psycopg is None:
        return False
    try:
        with connection() as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False
