"""Tests for dedicated RCA retrieval (§6).

The pipeline itself is covered by ``test_search``; here we assert the RCA layer
adds: its source default, the structured filter, and the over-fetch/trim so
``structured_only`` still honours ``top_k``.
"""

from __future__ import annotations

from retrieval.hybrid_search.rca import (
    RCA_SOURCES,
    has_structured_root_cause,
    search_root_causes,
    search_root_causes_detailed,
    select_structured,
)
from retrieval.hybrid_search.search import RetrievalOutcome
from shared.api_contracts.models import HistoryMatch, SourceType

STUB = "retrieval.hybrid_search.rca.search_history_detailed"


def _match(
    record_id: str,
    *,
    root_cause: str | None = None,
    resolution: str | None = None,
    source: SourceType = SourceType.RCA,
) -> HistoryMatch:
    return HistoryMatch(
        record_id=record_id,
        title=f"Doc {record_id}",
        source_type=source,
        score=0.5,
        snippet="snippet",
        root_cause=root_cause,
        resolution=resolution,
    )


def test_structured_detection():
    assert has_structured_root_cause(_match("a", root_cause="pool leak"))
    assert has_structured_root_cause(_match("b", resolution="restart nightly"))
    assert not has_structured_root_cause(_match("c"))
    assert not has_structured_root_cause(_match("d", root_cause="   "))


def test_select_structured_filters_only_when_asked():
    matches = [_match("a", root_cause="x"), _match("b")]
    assert select_structured(matches, structured_only=True) == [matches[0]]
    assert select_structured(matches, structured_only=False) == matches


def test_rca_search_defaults_to_rca_and_confluence(monkeypatch):
    captured: dict = {}

    def fake(query, top_k=None, conn=None, *, investigation_id=None, sources=None):
        captured["sources"] = sources
        captured["top_k"] = top_k
        return RetrievalOutcome(query=query, top_k=top_k or 0)

    monkeypatch.setattr(STUB, fake)

    assert search_root_causes("pool exhausted") == []
    assert captured["sources"] == list(RCA_SOURCES)
    assert captured["sources"] == ["RCA", "CONFLUENCE"]


def test_rca_search_accepts_an_explicit_source_override(monkeypatch):
    captured: dict = {}

    def fake(query, top_k=None, conn=None, *, investigation_id=None, sources=None):
        captured["sources"] = sources
        return RetrievalOutcome(query=query)

    monkeypatch.setattr(STUB, fake)

    search_root_causes("boom", sources=["RCA"])
    assert captured["sources"] == ["RCA"]


def test_structured_only_overfetches_then_trims_to_top_k(monkeypatch):
    """Filtering must not silently return fewer results than were asked for."""

    matches = [
        _match("structured", root_cause="deadlock in pool"),
        _match("unstructured"),
    ]
    captured: dict = {}

    def fake(query, top_k=None, conn=None, *, investigation_id=None, sources=None):
        captured["top_k"] = top_k
        outcome = RetrievalOutcome(query=query)
        # Mirror the real pipeline: the first request brings back everything.
        outcome.matches = matches + [_match(f"pad-{index}") for index in range(4)]
        return outcome

    monkeypatch.setattr(STUB, fake)

    results = search_root_causes("boom", top_k=2, structured_only=True)

    assert captured["top_k"] == 6  # 2 requested * 3 over-fetch
    assert [match.record_id for match in results] == ["structured"]
    assert len(results) <= 2


def test_structured_filter_can_be_left_off(monkeypatch):
    def fake(query, top_k=None, conn=None, *, investigation_id=None, sources=None):
        outcome = RetrievalOutcome(query=query)
        outcome.matches = [_match("structured", root_cause="x"), _match("unstructured")]
        return outcome

    monkeypatch.setattr(STUB, fake)

    results = search_root_causes_detailed("boom", top_k=5).matches
    assert [match.record_id for match in results] == ["structured", "unstructured"]


def test_rca_detailed_reports_stage_diagnostics(monkeypatch):
    def fake(query, top_k=None, conn=None, *, investigation_id=None, sources=None):
        outcome = RetrievalOutcome(query=query)
        outcome.sources_searched = ["RCA"]
        outcome.stages = []
        return outcome

    monkeypatch.setattr(STUB, fake)

    outcome = search_root_causes_detailed("boom")
    assert outcome.ok is True
    assert outcome.sources_searched == ["RCA"]
    assert outcome.as_dict()["retrieval_methods"] == []

