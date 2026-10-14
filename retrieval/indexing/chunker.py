"""Section-level chunking for finer retrieval.

Chunks always keep their parent document id so provenance is preserved. Chunk
embeddings are optional and only computed when embeddings are enabled.
"""

from __future__ import annotations

import re

import psycopg

from retrieval.embeddings.embed import (
    embed_texts,
    embeddings_enabled,
    sentence_transformers_available,
)

_SECTION_SPLIT = re.compile(r"\n\s*\n+")


def chunk_sections(body: str, max_chars: int = 800) -> list[str]:
    """Split ``body`` into sections, merging short sections up to ``max_chars``.

    A section here is a blank-line-delimited paragraph/block. Oversized blocks
    are hard-wrapped so no chunk exceeds ``max_chars``.
    """

    if not body or not body.strip():
        return []

    chunks: list[str] = []
    buffer = ""
    for block in _SECTION_SPLIT.split(body.strip()):
        block = block.strip()
        if not block:
            continue
        if len(block) > max_chars:
            if buffer:
                chunks.append(buffer)
                buffer = ""
            for start in range(0, len(block), max_chars):
                chunks.append(block[start : start + max_chars])
            continue
        if buffer and len(buffer) + len(block) + 2 > max_chars:
            chunks.append(buffer)
            buffer = block
        else:
            buffer = f"{buffer}\n\n{block}" if buffer else block

    if buffer:
        chunks.append(buffer)
    return chunks


def store_chunks(
    conn: psycopg.Connection,
    *,
    document_id: str,
    body: str,
    chunk_size: int = 800,
) -> int:
    """Replace a document's chunks. Returns the number of chunks stored."""

    chunks = chunk_sections(body, max_chars=chunk_size)
    conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
    if not chunks:
        conn.commit()
        return 0

    embeddings: list[list[float]] | None = None
    if embeddings_enabled() and sentence_transformers_available():
        embeddings = embed_texts(chunks)

    for index, content in enumerate(chunks):
        vector = embeddings[index] if embeddings is not None else None
        conn.execute(
            """
            INSERT INTO document_chunks (document_id, chunk_index, content, embedding)
            VALUES (%s, %s, %s, %s)
            """,
            (document_id, index, content, vector),
        )
    conn.commit()
    return len(chunks)
