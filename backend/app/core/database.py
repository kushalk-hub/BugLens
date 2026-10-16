"""PostgreSQL connectivity helpers shared by the backend."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg

from backend.app.core.config import get_settings


@contextmanager
def connection(timeout: int = 5) -> Iterator[psycopg.Connection]:
    """Yield a new connection, closing it afterwards.

    ``timeout`` bounds the initial connection attempt so the API fails fast
    instead of hanging when PostgreSQL is unreachable.
    """

    conn = psycopg.connect(get_settings().sqlalchemy_dsn(), connect_timeout=timeout)
    try:
        yield conn
    finally:
        conn.close()


def is_reachable() -> bool:
    """Return whether the database answers a trivial query."""

    try:
        with connection() as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False
