"""Validation for generated synthetic knowledge pages.

The generator's contract is that a page is long, sectioned, deterministic and
honest. Those properties are checked here rather than trusted, so a change to
the renderer that quietly shortens the pages, drops a section or leaks a
placeholder into the text fails loudly instead of degrading the index.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

# The renderer must produce at least this many sections (headings) per page.
MIN_SECTIONS = 18

# Word-count band. The lower bound guards against the "short stub" failure
# mode; the upper bound guards against runaway repetition.
MIN_WORDS = 700
MAX_WORDS = 4000

# Placeholders that must never survive into a generated page.
_PLACEHOLDER_PATTERNS = (
    re.compile(r"\bNone\b"),
    re.compile(r"\bnan\b", re.IGNORECASE),
    re.compile(r"\{[a-z_]+\}", re.IGNORECASE),
    re.compile(r"\bTODO\b"),
    re.compile(r"\bFIXME\b"),
    re.compile(r"\bLorem ipsum\b", re.IGNORECASE),
)

_HEADING_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*")


@dataclass
class ValidationResult:
    """Outcome of validating one generated document."""

    document_id: str
    ok: bool = True
    word_count: int = 0
    section_count: int = 0
    errors: list[str] = field(default_factory=list)

    def fail(self, message: str) -> None:
        self.ok = False
        self.errors.append(message)


def count_words(text: str) -> int:
    """Count the words in a document (tokens, not whitespace-separated runs)."""

    return len(_WORD_RE.findall(text or ""))


def section_headings(content: str) -> list[str]:
    """Return the ``##`` section headings of a document, in order."""

    return [match.strip() for match in _HEADING_RE.findall(content or "")]


def validate_document(
    document_id: str,
    title: str,
    content: str,
    *,
    required_headings: Sequence[str] = (),
    min_words: int = MIN_WORDS,
    max_words: int = MAX_WORDS,
    min_sections: int = MIN_SECTIONS,
) -> ValidationResult:
    """Validate one generated document and return the result."""

    result = ValidationResult(document_id=document_id)

    if not title or not title.strip():
        result.fail("title is empty")
    if not content or not content.strip():
        result.fail("content is empty")
        return result

    result.word_count = count_words(content)
    headings = section_headings(content)
    result.section_count = len(headings)

    if result.word_count < min_words:
        result.fail(f"only {result.word_count} words (minimum {min_words})")
    if result.word_count > max_words:
        result.fail(f"{result.word_count} words (maximum {max_words})")
    if result.section_count < min_sections:
        result.fail(f"only {result.section_count} sections (minimum {min_sections})")

    for heading in required_headings:
        if heading not in headings:
            result.fail(f"missing required section '{heading}'")

    if "Provenance and Limitations" not in headings:
        result.fail("missing the mandatory provenance section")

    for pattern in _PLACEHOLDER_PATTERNS:
        match = pattern.search(content)
        if match:
            result.fail(f"placeholder text leaked into the page: {match.group(0)!r}")

    if "synthetic" not in content.lower():
        result.fail("page does not state that it is synthetic")

    # A section with no body is a silent content hole.
    parts = content.split("\n## ")
    for part in parts[1:]:
        heading = part.splitlines()[0].strip()
        body = "\n".join(part.splitlines()[1:]).strip()
        if not body:
            result.fail(f"section '{heading}' is empty")

    return result
