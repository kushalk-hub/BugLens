"""Section-level chunking for finer retrieval.

Chunks always keep their parent document id so provenance is preserved. Chunk
embeddings are optional and only computed when embeddings are enabled.

Each chunk also carries the section heading it belongs to (a Markdown ``#``/``##``
line or an HTML ``<h1>``–``<h6>`` line), so a Confluence/RCA hit can point at the
named section rather than an arbitrary text prefix. Documents without headings
still chunk exactly as before (heading ``None``).

Each chunk additionally records its own ``content_hash`` and a copy of the
parent's ``document_type`` / ``parent_external_id`` / ``data_origin``, so a chunk
is usable as evidence on its own: it can be de-duplicated, attributed and
provenance-checked without joining back to the document row.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

import psycopg

from retrieval.config import get_settings
from retrieval.embeddings.embed import embeddings_enabled, sentence_transformers_available
from retrieval.embeddings.pipeline import EmbeddingStatus, embed_texts_batched

_SECTION_SPLIT = re.compile(r"\n\s*\n+")
_MD_HEADING = re.compile(r"^#{1,6}\s+(.+)$")
_HTML_HEADING = re.compile(r"^<h[1-6][^>]*>(.*?)</h[1-6]>\s*$", re.IGNORECASE | re.DOTALL)
_TAGS = re.compile(r"<[^>]+>")


@dataclass(slots=True)
class DocumentChunks:
    """The chunks of one document, ready for a bulk write."""

    document_id: str
    document_type: str | None = None
    data_origin: str | None = None
    parent_external_id: str | None = None
    chunks: list[tuple[str, str | None]] = field(default_factory=list)
    vectors: list[list[float] | None] | None = None
    # Status recorded for a chunk whose vector is missing. ``FAILED`` when an
    # embedding run happened and did not produce this chunk, so a missing vector
    # is never silently indexed as if it had succeeded.
    fallback_status: str = "NOT_REQUESTED"


def chunk_content_hash(content: str) -> str:
    """Stable SHA-256 hash of a chunk's text."""

    return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()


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
    body: str, max_chars: int = 800, overlap: int = 0
) -> list[tuple[str, str | None]]:
    """Split ``body`` into ``(content, heading)`` sections.

    Merging and hard-wrapping behave exactly like :func:`chunk_sections`, except
    that a block declaring a heading always begins a *new* chunk so a hit can
    point at the named section. Documents without headings chunk identically to
    before.

    ``overlap`` is the number of trailing characters of a chunk that are
    repeated at the start of the next chunk. It keeps a sentence that straddles
    a chunk boundary retrievable from either side. ``0`` (the default) keeps
    the original behaviour byte for byte.
    """

    if not body or not body.strip():
        return []

    overlap = max(0, int(overlap))
    chunks: list[tuple[str, str | None]] = []
    buffer = ""
    buffer_heading: str | None = None
    current_heading: str | None = None
    previous_tail = ""

    def _emit(content: str, heading: str | None) -> None:
        nonlocal previous_tail
        chunks.append((content, heading))
        previous_tail = content[-overlap:] if overlap else ""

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

    if not overlap or len(chunks) < 2:
        return chunks

    # Re-apply the overlap: each chunk after the first is prefixed with the
    # tail of its predecessor. The prefix is kept out of the heading so the
    # section attribution stays correct.
    overlapped: list[tuple[str, str | None]] = [chunks[0]]
    for index in range(1, len(chunks)):
        content, heading = chunks[index]
        tail = chunks[index - 1][0][-overlap:]
        if tail and not content.startswith(tail):
            content = f"{tail}\n\n{content}"
        overlapped.append((content, heading))
    return overlapped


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
    document_type: str | None = None,
    parent_external_id: str | None = None,
    data_origin: str | None = None,
    fallback_status: str | None = None,
) -> int:
    """Replace a document's chunks. Does **not** commit — the caller owns the transaction.

    ``embeddings[i]`` is the vector for ``chunks[i]`` (``None`` where embedding
    was skipped or failed); its presence is recorded per chunk so a failed
    embedding is never silently indexed as if it succeeded. ``headings[i]`` is the
    section heading for ``chunks[i]`` (``None`` when the chunk has none).

    ``fallback_status`` is recorded for a chunk without a vector. When it is not
    given it is derived: ``FAILED`` if an embedding list was supplied (a run
    happened and this chunk did not come out of it), ``NOT_REQUESTED`` if no
    embedding was attempted at all.
    """

    conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
    if not chunks:
        return 0

    if fallback_status is None:
        fallback_status = (
            EmbeddingStatus.FAILED.value
            if embeddings is not None
            else EmbeddingStatus.NOT_REQUESTED.value
        )
    rows = []
    for index, content in enumerate(chunks):
        vector = embeddings[index] if embeddings is not None else None
        heading = headings[index] if headings is not None else None
        chunk_status = EmbeddingStatus.EMBEDDED.value if vector is not None else fallback_status
        rows.append(
            (
                document_id,
                index,
                content,
                heading,
                vector,
                model,
                chunk_status,
                chunk_content_hash(content),
                document_type,
                parent_external_id,
                data_origin,
            )
        )
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO document_chunks
                (document_id, chunk_index, content, heading, embedding,
                 embedding_model, embedding_status,
                 content_hash, document_type, parent_external_id, data_origin)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            rows,
        )
    return len(chunks)


def replace_chunks_for_documents(
    conn: psycopg.Connection,
    *,
    entries: Sequence[DocumentChunks],
    model: str | None = None,
) -> int:
    """Replace the chunks of *many* documents with two statements.

    ``entries`` is one :class:`DocumentChunks` per document. All old chunks are
    deleted in one statement and all new chunks are inserted with a single
    ``executemany``, which is what makes a multi-thousand-document ingestion
    finish in seconds instead of minutes.

    The caller owns the transaction.
    """

    if not entries:
        return 0

    document_ids = [entry.document_id for entry in entries]
    conn.execute(
        "DELETE FROM document_chunks WHERE document_id = ANY(%s::uuid[])",
        (document_ids,),
    )

    status = (
        EmbeddingStatus.EMBEDDED.value
        if any(entry.vectors for entry in entries)
        else EmbeddingStatus.NOT_REQUESTED.value
    )
    rows: list[tuple] = []
    for entry in entries:
        entry_status = entry.fallback_status or status
        for index, (content, heading) in enumerate(entry.chunks):
            vector = (
                entry.vectors[index]
                if entry.vectors is not None and index < len(entry.vectors)
                else None
            )
            chunk_status = EmbeddingStatus.EMBEDDED.value if vector is not None else entry_status
            rows.append(
                (
                    entry.document_id,
                    index,
                    content,
                    heading,
                    vector,
                    model,
                    chunk_status,
                    chunk_content_hash(content),
                    entry.document_type,
                    entry.parent_external_id,
                    entry.data_origin,
                )
            )

    if rows:
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO document_chunks
                    (document_id, chunk_index, content, heading, embedding,
                     embedding_model, embedding_status,
                     content_hash, document_type, parent_external_id, data_origin)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                rows,
            )
    return len(rows)


def store_chunks(
    conn: psycopg.Connection,
    *,
    document_id: str,
    body: str,
    chunk_size: int = 800,
    overlap: int | None = None,
    document_type: str | None = None,
    parent_external_id: str | None = None,
    data_origin: str | None = None,
) -> int:
    """Replace a document's chunks, embedding them when possible. Commits."""

    settings = get_settings()
    if overlap is None:
        overlap = settings.retrieval_chunk_overlap

    entries = chunk_sections_with_headings(
        body, max_chars=chunk_size, overlap=overlap
    )
    if not entries:
        conn.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
        conn.commit()
        return 0

    contents = [content for content, _ in entries]
    headings = [heading for _, heading in entries]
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
        document_type=document_type,
        parent_external_id=parent_external_id,
        data_origin=data_origin,
    )
    conn.commit()
    return stored

