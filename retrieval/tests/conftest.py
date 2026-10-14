"""Fixtures for retrieval tests.

Pure-Python tests run anywhere. Database-backed tests use a live PostgreSQL
connection and roll back at teardown; if the database is unavailable they are
skipped rather than failed.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def _disable_embeddings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Force the deterministic TF-IDF path so tests need no model download."""

    monkeypatch.setenv("RETRIEVAL_EMBEDDINGS_ENABLED", "false")
    from retrieval.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def conn() -> Iterator[object]:
    """A live connection that is rolled back afterwards (skips if unavailable)."""

    try:
        from retrieval.db import connect

        connection = connect()
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"PostgreSQL not available: {exc}")
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()
