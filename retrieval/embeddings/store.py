"""Vector serialisation helpers for pgvector.

``pgvector.psycopg.register_vector`` already adapts Python lists/arrays to the
``vector`` type, so most code passes lists directly. These helpers exist for the
few places that need an explicit textual literal (e.g. raw SQL casts).
"""

from __future__ import annotations


def vector_literal(values: list[float]) -> str:
    """Return a pgvector textual literal, e.g. ``[0.1,0.2]``."""

    return "[" + ",".join(repr(float(v)) for v in values) + "]"


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity in ``[-1, 1]`` (0.0 if either vector is empty)."""

    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)
