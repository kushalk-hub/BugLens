"""Deterministic retrieval explanations.

An explanation states *why this document was returned*. Every clause below is
derived from data that is already present in the result set — the query, the
matched terms, the section heading, the stage that surfaced the document, the
raw vector similarity and the document's provenance.

Nothing here is inferred, guessed or generated: if no provable reason exists
for a match, the explanation says exactly that instead of inventing one. That
keeps the explanation auditable against the evidence it describes.
"""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Function words carry no retrieval signal, so they are excluded from the
# "matched terms" clause. Kept short on purpose: anything not listed still
# counts as a term match.
_STOPWORDS = frozenset(
    """
    a an the and or of to in on for with is are was were be been being
    this that these those it its as at by from not no but if then than
    when we i you he she they them his her their our your my me us
    do does did done have has had can could should would will shall
    about into over under again further once here there all any both
    each few more most other some such only own same so too very
    """.split()
)

_SOURCE_DESCRIPTIONS = {
    "MANUAL": "manually added record",
    "JIRA": "Jira issue",
    "GITHUB_ISSUE": "GitHub issue",
    "GITHUB_PR": "GitHub pull request",
    "CONFLUENCE": "Confluence page",
    "RCA": "root cause analysis",
    "SYNTHETIC": "synthetic corpus record",
    "BUGZILLA": "Bugzilla report",
}

_DOCUMENT_DESCRIPTIONS = {
    "BUG": "bug report",
    "ISSUE": "issue report",
    "COMMENT": "comment",
    "LOG": "log entry",
    "RESOLUTION_REPORT": "resolution report",
    "CONFLUENCE": "Confluence page",
    "RCA": "root cause analysis",
    "PR": "pull request",
    "MANUAL": "manually added record",
}


def query_terms(query: str) -> list[str]:
    """Return the meaningful lowercase terms of a query, in order, de-duplicated."""

    terms: list[str] = []
    for token in _TOKEN_RE.findall(query.lower()):
        if token in _STOPWORDS or len(token) < 2:
            continue
        if token not in terms:
            terms.append(token)
    return terms


def matching_terms(query: str, *texts: str | None) -> list[str]:
    """Return the query terms that literally occur in the given texts.

    This is a substring test on the raw text (not a stem), so every returned
    term is directly verifiable by looking at the document.
    """

    haystack = " ".join(part for part in texts if part).lower()
    if not haystack:
        return []
    return [term for term in query_terms(query) if term in haystack]


def describe_source(source_type: str | None, document_type: str | None) -> str:
    """Human description of where a document came from and what it is."""

    if document_type and document_type in _DOCUMENT_DESCRIPTIONS:
        kind = _DOCUMENT_DESCRIPTIONS[document_type]
    elif source_type and source_type in _SOURCE_DESCRIPTIONS:
        kind = _SOURCE_DESCRIPTIONS[source_type]
    else:
        kind = "historical record"

    if source_type and source_type in _SOURCE_DESCRIPTIONS:
        origin = _SOURCE_DESCRIPTIONS[source_type]
    else:
        origin = "unknown source"

    if kind.lower() == origin.lower():
        return origin
    return f"{kind} from {origin}"


def build_explanation(
    query: str,
    *,
    title: str | None = None,
    snippet: str | None = None,
    section: str | None = None,
    component: str | None = None,
    source_type: str | None = None,
    document_type: str | None = None,
    data_origin: str | None = None,
    retrieval_methods: list[str] | None = None,
    similarity_score: float | None = None,
    fused_score: float | None = None,
) -> str:
    """Build a deterministic, evidence-based explanation for one match."""

    parts: list[str] = []

    terms = matching_terms(query, title, snippet, section)
    if terms:
        shown = ", ".join(f"'{term}'" for term in terms[:6])
        suffix = ", …" if len(terms) > 6 else ""
        parts.append(f"Matched query terms {shown}{suffix}")
    else:
        parts.append("No literal query term in the matched text")

    if section:
        parts.append(f"Best-matching section: {section}")
    if component:
        parts.append(f"Component: {component}")

    if similarity_score is not None:
        parts.append(f"Vector similarity {similarity_score:.3f}")
    if fused_score is not None:
        parts.append(f"Fused score {fused_score:.3f}")

    if retrieval_methods:
        parts.append(f"Retrieved by {', '.join(retrieval_methods)}")

    origin = describe_source(source_type, document_type)
    if data_origin == "synthetic":
        origin = f"{origin} (synthetic data, not a real system of record)"
    elif data_origin == "real":
        origin = f"{origin} (real recorded history)"
    parts.append(f"Source: {origin}")

    return ". ".join(parts)
