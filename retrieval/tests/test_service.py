"""Tests for the retrieval service surface (``match_new_bug``)."""

from __future__ import annotations

import retrieval.hybrid_search.search as search_module
import retrieval.service as service


def test_build_query_joins_non_empty_fields() -> None:
    assert service.build_query("T", "D", "steps", "trace") == "T\nD\nsteps\ntrace"
    assert service.build_query("T", None, "", "  ") == "T"
    assert service.build_query(None, None, None, None) == ""


def test_match_new_bug_empty_query_skips_search(monkeypatch) -> None:
    calls: list[tuple] = []
    monkeypatch.setattr(search_module, "search_history", lambda *a, **k: calls.append((a, k)))

    assert service.match_new_bug("", "   ") == []
    assert calls == []


def test_match_new_bug_forwards_query_and_top_k(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_search(query, top_k=None, conn=None):
        captured.update(query=query, top_k=top_k, conn=conn)
        return ["match"]

    monkeypatch.setattr(search_module, "search_history", fake_search)

    result = service.match_new_bug(
        "Checkout crashes",
        "TypeError when price is None",
        repro_steps="1. add item",
        top_k=5,
        conn="CONN",
    )

    assert result == ["match"]
    assert captured["query"] == "Checkout crashes\nTypeError when price is None\n1. add item"
    assert captured["top_k"] == 5
    assert captured["conn"] == "CONN"
