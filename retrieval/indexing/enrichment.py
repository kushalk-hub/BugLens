"""Fold comments and previous fixes into a single searchable document body.

Historical records often keep the useful signal split across structured fields
(Symptom / Root cause / Fix / Comments). Hybrid search indexes one text field
(``indexed_documents.body``), so a new bug about the *same* problem is only found
if those fields are searchable. These helpers append labelled sections — comment
threads (with authors when present) and the previous fix — to the body text.

The enrichment is purely additive and never fabricates content: a missing field
contributes nothing.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

_LABELS: dict[str, str] = {
    "root_cause": "Root cause",
    "fix": "Previous fix",
    "comments": "Comments",
}

#: Labels RCA records use in prose, mapped onto the structured metadata fields
#: the RCA filter (``structured_only``) keys on.
_RCA_SECTION_ALIASES: dict[str, str] = {
    "root cause": "root_cause",
    "rootcause": "root_cause",
    "fix": "resolution",
    "resolution": "resolution",
    "previous fix": "resolution",
    "trigger": "triggering_conditions",
    "triggering conditions": "triggering_conditions",
    "contributing factors": "contributing_factors",
    "corrective actions": "corrective_actions",
    "prevention": "preventive_actions",
    "preventive actions": "preventive_actions",
}

_RCA_LABEL = re.compile(r"^\s*([A-Za-z][A-Za-z0-9 /'_-]{1,40}?)\s*:\s*(.*)$")


def _format_comment(comment: Any) -> str:
    """Render one comment (a string or a mapping with author/body keys)."""

    if isinstance(comment, Mapping):
        author = comment.get("author") or comment.get("user") or comment.get("login")
        body = comment.get("body") or comment.get("text") or comment.get("comment") or ""
        body = str(body).strip()
        if author and body:
            return f"{str(author).strip()}: {body}"
        return body
    return str(comment).strip()


def format_comments(comments: Any) -> str:
    """Normalise a comment thread (string, list, or mapping) into one string."""

    if comments is None:
        return ""
    if isinstance(comments, str):
        return comments.strip()
    if isinstance(comments, Mapping):
        return _format_comment(comments)
    if isinstance(comments, Iterable):
        rendered = [_format_comment(item) for item in comments]
        return "\n".join(line for line in rendered if line)
    return str(comments).strip()


def enrich_body(
    base_body: str | None,
    *,
    root_cause: str | None = None,
    previous_fix: str | None = None,
    comments: Any = None,
) -> str:
    """Return ``base_body`` with labelled Root-cause / Previous-fix / Comments sections."""

    parts: list[str] = []
    base = (base_body or "").strip()
    if base:
        parts.append(base)
    if root_cause and root_cause.strip():
        parts.append(f"{_LABELS['root_cause']}: {root_cause.strip()}")
    if previous_fix and previous_fix.strip():
        parts.append(f"{_LABELS['fix']}: {previous_fix.strip()}")
    formatted_comments = format_comments(comments)
    if formatted_comments:
        parts.append(f"{_LABELS['comments']}:\n{formatted_comments}")
    return "\n".join(parts)


def enrich_record_body(record: Mapping[str, Any]) -> str:
    """Build a body from a CSV/JSON record, folding in enrichment fields."""

    return enrich_body(
        record.get("body"),
        root_cause=record.get("root_cause"),
        previous_fix=record.get("previous_fix") or record.get("fix"),
        comments=record.get("comments"),
    )


def extract_rca_metadata(body: str | None) -> dict[str, str]:
    """Recover structured RCA fields from a labelled body.

    RCA records frequently carry their signal as labelled prose (``Root cause: …``,
    ``Fix: …``) instead of separate columns. This reads those labels back into the
    structured fields the RCA filter keys on. It only ever copies text that is
    present: an unrecognised or empty label yields nothing, and a value continues
    onto following lines until the next label.
    """

    if not body:
        return {}

    found: dict[str, str] = {}
    current: str | None = None
    for raw_line in body.splitlines():
        match = _RCA_LABEL.match(raw_line)
        if match:
            current = _RCA_SECTION_ALIASES.get(match.group(1).strip().lower())
            value = match.group(2).strip()
            if current and value:
                prior = found.get(current)
                found[current] = f"{prior} {value}".strip() if prior else value
        elif current and raw_line.strip():
            found[current] = f"{found[current]} {raw_line.strip()}".strip()
    return found
