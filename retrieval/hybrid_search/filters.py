"""Source-aware SQL filter fragments shared by every retriever.

Source identity must survive *every* stage of the pipeline, so filtering
happens in the database (cheapest place) rather than after fusion — and an
empty result for a filtered source is therefore meaningful, not an accident of
post-filtering.

The same fragment builder is used for the document-level queries and for the
chunk-level queries (which join ``indexed_documents``), so every filter can be
emitted with an explicit table alias. That matters: ``document_type`` and
``data_origin`` exist on *both* tables after migration 0005, so an unaliased
reference would be an ambiguous-column error rather than a filter.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

SUPPORTED_SOURCES = (
    "MANUAL",
    "JIRA",
    "GITHUB_ISSUE",
    "GITHUB_PR",
    "CONFLUENCE",
    "RCA",
    "SYNTHETIC",
    "BUGZILLA",
)

SUPPORTED_DOCUMENT_TYPES = (
    "BUG",
    "ISSUE",
    "COMMENT",
    "LOG",
    "RESOLUTION_REPORT",
    "CONFLUENCE",
    "RCA",
    "PR",
    "MANUAL",
)

SUPPORTED_DATA_ORIGINS = ("real", "synthetic")

SUPPORTED_VERIFICATION_STATUSES = ("VERIFIED", "NOT_VERIFIED", "NEEDS_REVIEW")


def normalize_sources(sources: Iterable[str] | None) -> list[str] | None:
    """Upper-case, de-duplicate and drop unknown source names.

    Returns ``None`` when no filter applies (i.e. "search everything").
    """

    if sources is None:
        return None
    cleaned: list[str] = []
    for source in sources:
        name = str(source).strip().upper()
        if not name or name in cleaned:
            continue
        if name in SUPPORTED_SOURCES:
            cleaned.append(name)
    return cleaned or None


def normalize_document_types(values: Iterable[str] | None) -> tuple[str, ...] | None:
    """Upper-case, de-duplicate and drop unknown document types."""

    return _normalize_values(values, SUPPORTED_DOCUMENT_TYPES, upper=True)


def normalize_data_origins(values: Iterable[str] | None) -> tuple[str, ...] | None:
    """Lower-case, de-duplicate and drop unknown data origins."""

    return _normalize_values(values, SUPPORTED_DATA_ORIGINS, upper=False)


def normalize_verification_statuses(
    values: Iterable[str] | None,
) -> tuple[str, ...] | None:
    """Upper-case, de-duplicate and drop unknown verification statuses."""

    return _normalize_values(values, SUPPORTED_VERIFICATION_STATUSES, upper=True)


def _normalize_values(
    values: Iterable[str] | None,
    allowed: tuple[str, ...],
    *,
    upper: bool,
) -> tuple[str, ...] | None:
    if values is None:
        return None
    cleaned: list[str] = []
    for value in values:
        name = str(value).strip()
        if not name:
            continue
        name = name.upper() if upper else name.lower()
        if name in cleaned:
            continue
        if name in allowed:
            cleaned.append(name)
    return tuple(cleaned) or None


def _clean_scalar(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


@dataclass(frozen=True)
class DocumentFilters:
    """Structured, SQL-level retrieval filters.

    Every field is optional; ``None`` means "do not filter on this dimension".
    A filter that matches nothing is a *meaningful* empty result, so the
    filters are pushed into the database rather than applied after fusion.
    """

    sources: tuple[str, ...] | None = None
    document_types: tuple[str, ...] | None = None
    data_origins: tuple[str, ...] | None = None
    verification_statuses: tuple[str, ...] | None = None
    related_bug_id: str | None = None
    component: str | None = None
    project_id: str | None = None

    @classmethod
    def build(
        cls,
        *,
        sources: Iterable[str] | None = None,
        document_types: Iterable[str] | None = None,
        data_origins: Iterable[str] | None = None,
        verification_statuses: Iterable[str] | None = None,
        related_bug_id: str | None = None,
        component: str | None = None,
        project_id: str | None = None,
    ) -> DocumentFilters:
        """Construct filters, dropping unknown values instead of erroring."""

        return cls(
            sources=tuple(normalize_sources(sources) or ()) or None,
            document_types=normalize_document_types(document_types),
            data_origins=normalize_data_origins(data_origins),
            verification_statuses=normalize_verification_statuses(
                verification_statuses
            ),
            related_bug_id=_clean_scalar(related_bug_id),
            component=_clean_scalar(component),
            project_id=_clean_scalar(project_id),
        )

    def with_sources(self, sources: Iterable[str] | None) -> DocumentFilters:
        """Return a copy with ``sources`` replaced (used to merge legacy args)."""

        return DocumentFilters(
            sources=tuple(normalize_sources(sources) or ()) or None,
            document_types=self.document_types,
            data_origins=self.data_origins,
            verification_statuses=self.verification_statuses,
            related_bug_id=self.related_bug_id,
            component=self.component,
            project_id=self.project_id,
        )

    @property
    def is_empty(self) -> bool:
        """True when this filter set constrains nothing."""

        return not any(
            (
                self.sources,
                self.document_types,
                self.data_origins,
                self.verification_statuses,
                self.related_bug_id,
                self.component,
                self.project_id,
            )
        )

    def clause(self, alias: str = "") -> tuple[str, list]:
        """Return ``(sql_fragment, params)`` for a WHERE clause.

        The fragment is ``''`` when no filter applies, so callers can
        interpolate it unconditionally. ``alias`` is the table prefix for the
        *document* columns (e.g. ``"d."`` in a chunk join).
        """

        parts: list[str] = []
        params: list = []

        if self.sources:
            parts.append(f" AND {alias}source_type = ANY(%s::text[])")
            params.append(list(self.sources))
        if self.document_types:
            parts.append(f" AND {alias}document_type = ANY(%s::text[])")
            params.append(list(self.document_types))
        if self.data_origins:
            parts.append(f" AND {alias}data_origin = ANY(%s::text[])")
            params.append(list(self.data_origins))
        if self.verification_statuses:
            parts.append(f" AND {alias}verification_status = ANY(%s::text[])")
            params.append(list(self.verification_statuses))
        if self.related_bug_id:
            parts.append(f" AND {alias}related_bug_id = %s")
            params.append(self.related_bug_id)
        if self.component:
            parts.append(f" AND {alias}component = %s")
            params.append(self.component)
        if self.project_id:
            parts.append(f" AND {alias}project_id = %s")
            params.append(self.project_id)

        return "".join(parts), params


def source_filter_clause(sources: list[str] | None) -> tuple[str, list[list[str]]]:
    """Return ``(sql_fragment, params)`` for an optional ``source_type`` filter.

    The fragment is ``''`` when no filter applies, so callers can interpolate it
    unconditionally into a ``WHERE``-less or already-filtered statement.
    """

    if not sources:
        return "", []
    return " AND source_type = ANY(%s::text[])", [list(sources)]
