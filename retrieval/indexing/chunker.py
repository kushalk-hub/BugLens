"""Section-level chunking for finer retrieval.

Chunks always keep their parent document id so provenance is preserved. Chunk
embeddings are optional and only computed when embeddings are enabled.
"""

from __future__ import annotations

import re

import psycopg

from retrieval.config import get_settings
from retrieval.embeddings.embed import embeddings_enabled, sentence_transformers_available
from retrieval.embeddings.pipeline import EmbeddingStatus, embed_texts_batched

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


def replace_chunks(
    conn: psycopg.Connection,
    *,
    document_id: str,
    chunks: list[str],
    embeddings: list[list[float] | None] | None = None,
    model: str | None = None,
) -> int:
    """Replace a document's chunks. Does **not** commit — the caller owns the transaction.

    ``embeddings[i]`` is the vector for ``chunks[i]`` (``None`` where embedding
    was skipped or failed); its presence is recorded per chunk so a failed
    embedding is never silently indexed as if it succeeded.
    """

    conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
    if not chunks:
        return 0

    status = EmbeddingStatus.EMBEDDED.value if embeddings else EmbeddingStatus.NOT_REQUESTED.value
    for index, content in enumerate(chunks):
        vector = embeddings[index] if embeddings is not None else None
        chunk_status = EmbeddingStatus.EMBEDDED.value if vector is not None else status
        conn.execute(
            """
            INSERT INTO document_chunks
                (document_id, chunk_index, content, embedding, embedding_model, embedding_status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (document_id, index, content, vector, model, chunk_status),
        )
    return len(chunks)


def store_chunks(
    conn: psycopg.Connection,
    *,
    document_id: str,
    body: str,
    chunk_size: int = 800,
) -> int:
    """Replace a document's chunks, embedding them when possible. Commits."""

    chunks = chunk_sections(body, max_chars=chunk_size)
    if not chunks:
        conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
        conn.commit()
        return 0

    settings = get_settings()
    embeddings: list[list[float] | None] | None = None
    if embeddings_enabled() and sentence_transformers_available():
        outcome = embed_texts_batched(chunks)
        embeddings = outcome.vectors
    stored = replace_chunks(
        conn,
        document_id=document_id,
        chunks=chunks,
        embeddings=embeddings,
        model=settings.embedding_model if embeddings else None,
    )
    conn.commit()
    return stored

