"""Section-level chunking for finer retrieval.

Chunks always keep their parent document id so provenance is preserved. Chunk
embeddings are optional and only computed when embeddings are enabled.

Each chunk also carries the section heading it belongs to (a Markdown ``#``/``##``
line or an HTML ``<h1>``–``<h6>`` line), so a Confluence/RCA hit can point at the
named section rather than an arbitrary text prefix. Documents without headings
still chunk exactly as before (heading ``None``).
"""

from __future__ import annotations

import re

import psycopg

from retrieval.config import get_settings
from retrieval.embeddings.embed import embeddings_enabled, sentence_transformers_available
from retrieval.embeddings.pipeline import EmbeddingStatus, embed_texts_batched

_SECTION_SPLIT = re.compile(r"\n\s*\n+")
_MD_HEADING = re.compile(r"^#{1,6}\s+(.+)$")
_HTML_HEADING = re.compile(r"^<h[1-6][^>]*>(.*?)</h[1-6]>\s*$", re.IGNORECASE | re.DOTALL)
_TAGS = re.compile(r"<[^>]+>")


def _block_heading(block: str) -> str | None:
    """Return the section heading a block declares, or ``None``."""

    first_line = block.splitlines()[0].strip()
    markdown = _MD_HEADING.match(first_line)
    if markdown:
        return markdown.group(1).strip() or None
    html = _HTML_HEADING.match(first_line)
    if html:
        text = _TAGS.sub("", html.group(1)).strip()
        return text or None
    return None


def chunk_sections_with_headings(
    body: str, max_chars: int = 800
) -> list[tuple[str, str | None]]:
    """Split ``body`` into ``(content, heading)`` sections.

    Merging and hard-wrapping behave exactly like :func:`chunk_sections`, except
    that a block declaring a heading always begins a *new* chunk so a hit can
    point at the named section. Documents without headings chunk identically to
    before.
    """

    if not body or not body.strip():
        return []

    chunks: list[tuple[str, str | None]] = []
    buffer = ""
    buffer_heading: str | None = None
    current_heading: str | None = None

    def _emit(content: str, heading: str | None) -> None:
        chunks.append((content, heading))

    for block in _SECTION_SPLIT.split(body.strip()):
        block = block.strip()
        if not block:
            continue
        heading = _block_heading(block)
        if heading is not None:
            if buffer:
                _emit(buffer, buffer_heading)
                buffer = ""
                buffer_heading = None
            current_heading = heading
        if len(block) > max_chars:
            if buffer:
                _emit(buffer, buffer_heading)
                buffer = ""
                buffer_heading = None
            for start in range(0, len(block), max_chars):
                _emit(block[start : start + max_chars], current_heading)
            continue
        if buffer and len(buffer) + len(block) + 2 > max_chars:
            _emit(buffer, buffer_heading)
            buffer = block
            buffer_heading = current_heading
        elif buffer:
            buffer = f"{buffer}\n\n{block}"
        else:
            buffer = block
            buffer_heading = current_heading

    if buffer:
        _emit(buffer, buffer_heading)
    return chunks


def chunk_sections(body: str, max_chars: int = 800) -> list[str]:
    """Split ``body`` into sections, merging short sections up to ``max_chars``.

    A section here is a blank-line-delimited paragraph/block. Oversized blocks
    are hard-wrapped so no chunk exceeds ``max_chars``.
    """

    return [content for content, _ in chunk_sections_with_headings(body, max_chars)]


def replace_chunks(
    conn: psycopg.Connection,
    *,
    document_id: str,
    chunks: list[str],
    embeddings: list[list[float] | None] | None = None,
    model: str | None = None,
    headings: list[str | None] | None = None,
) -> int:
    """Replace a document's chunks. Does **not** commit — the caller owns the transaction.

    ``embeddings[i]`` is the vector for ``chunks[i]`` (``None`` where embedding
    was skipped or failed); its presence is recorded per chunk so a failed
    embedding is never silently indexed as if it succeeded. ``headings[i]`` is the
    section heading for ``chunks[i]`` (``None`` when the chunk has none).
    """

    conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
    if not chunks:
        return 0

    status = EmbeddingStatus.EMBEDDED.value if embeddings else EmbeddingStatus.NOT_REQUESTED.value
    for index, content in enumerate(chunks):
        vector = embeddings[index] if embeddings is not None else None
        heading = headings[index] if headings is not None else None
        chunk_status = EmbeddingStatus.EMBEDDED.value if vector is not None else status
        conn.execute(
            """
            INSERT INTO document_chunks
                (document_id, chunk_index, content, heading, embedding,
                 embedding_model, embedding_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (document_id, index, content, heading, vector, model, chunk_status),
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

    entries = chunk_sections_with_headings(body, max_chars=chunk_size)
    if not entries:
        conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
        conn.commit()
        return 0

    contents = [content for content, _ in entries]
    headings = [heading for _, heading in entries]
    settings = get_settings()
    embeddings: list[list[float] | None] | None = None
    if embeddings_enabled() and sentence_transformers_available():
        outcome = embed_texts_batched(contents)
        embeddings = outcome.vectors
    stored = replace_chunks(
        conn,
        document_id=document_id,
        chunks=contents,
        embeddings=embeddings,
        model=settings.embedding_model if embeddings else None,
        headings=headings,
    )
    conn.commit()
    return stored

