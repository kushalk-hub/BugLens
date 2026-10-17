"""Tests for the real AST-derived graphify artifact renderer."""

from __future__ import annotations

import json
import re

import pytest

from code_intelligence.graph.builder import build_repo_graph
from shared.api_contracts.models import CodeLocation

from backend.app.services.graphify_render import (
    graph_stats,
    render_graphify_html,
    safe_json_script,
    truncate_graph,
)

FIXTURE = "tests/fixtures/graph_fixture_repo"

DATA_RE = re.compile(
    r'<script type="application/json" id="buglens-graph-data">(.*?)</script>',
    re.S,
)


def _graph():
    return build_repo_graph(FIXTURE)


def test_fixture_stats():
    g = _graph()
    stats = graph_stats(g)
    assert stats["files"] == 4
    assert stats["symbols"] > 0
    # core.py imports util.py
    edges = [(n_src.file_path, n_dst.file_path) for n_src, n_dst in
             ((g.nodes[e.src], g.nodes[e.dst]) for e in g.edges if e.kind == "imports")]
    assert any(src.endswith("core.py") and dst.endswith("util.py") for src, dst in edges)


def test_html_contains_files_and_symbols_escaped():
    g = _graph()
    html = render_graphify_html(g, [], "Coupon bug")
    assert "Coupon bug" in html
    for node in g.nodes:
        assert node.file_path in html
        if node.symbol:
            assert node.symbol in html


def test_html_has_both_tabs_and_parsable_json():
    g = _graph()
    html = render_graphify_html(g, [], "title")
    assert "Code Graph" in html
    assert "AST Tree" in html
    m = DATA_RE.search(html)
    assert m, "no data block"
    data = json.loads(m.group(1))
    assert data["schema"] == "buglens.repo-graph.v1"
    assert data["stats"] == graph_stats(g)
    assert data["stats"]["files"] == 4


def test_safe_json_script_round_trips_and_never_emits_raw_script():
    payload = {"s": "</script><img onerror=x>", "a": "<a>&' \u2028 \u2029", "n": 5}
    out = safe_json_script(payload)
    assert "</script>" not in out
    assert json.loads(out) == payload


def test_title_injection_escaped():
    g = _graph()
    title = "<script>alert(1)</script>"
    html = render_graphify_html(g, [], title)
    assert title not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_truncate_drops_symbols_first_and_cleans_edges():
    g = _graph()
    # cap below symbol count but above file count
    t = truncate_graph(g, 4)
    assert t.truncated is True
    assert t.dropped_symbols > 0
    assert t.dropped_files == 0
    # no dangling edges
    for e in t.edges:
        assert e.src < len(t.nodes) and e.dst < len(t.nodes)
    # all defines edges that targeted dropped symbols are gone
    assert all(e.kind != "defines" or t.nodes[e.dst] is not None for e in t.edges)


def test_truncate_drops_files_when_files_alone_exceed_cap():
    g = _graph()
    t = truncate_graph(g, 2)
    assert t.truncated is True
    assert t.dropped_files > 0
    assert sum(1 for n in t.nodes if n.kind == "file") <= 2
    # stats reflect post-cleanup counts
    assert graph_stats(t)["files"] == sum(1 for n in t.nodes if n.kind == "file")


def test_truncation_is_deterministic():
    g1 = _graph()
    g2 = _graph()
    t1 = truncate_graph(g1, 6)
    t2 = truncate_graph(g2, 6)
    nodes1 = [(n.kind, n.file_path, n.symbol, n.start_line) for n in t1.nodes]
    nodes2 = [(n.kind, n.file_path, n.symbol, n.start_line) for n in t2.nodes]
    assert nodes1 == nodes2
    edges1 = [(e.kind, e.src, e.dst) for e in t1.edges]
    edges2 = [(e.kind, e.src, e.dst) for e in t2.edges]
    assert edges1 == edges2


def test_stats_match_graph_stats():
    g = _graph()
    t = truncate_graph(g, 6)
    html = render_graphify_html(t, [], "x")
    m = DATA_RE.search(html)
    assert m
    data = json.loads(m.group(1))
    assert data["stats"] == graph_stats(t)


def test_flagged_unmatched_shown_in_legend():
    g = _graph()
    flagged = [CodeLocation(file_path="does/not/exist.py", symbol="ghost", start_line=99, reason="r")]
    html = render_graphify_html(g, flagged, "x")
    assert "not in graph" in html
    assert "ghost" in html


def test_flagged_matched_marks_node():
    g = _graph()
    core_path = next(n.file_path for n in g.nodes if n.file_path.endswith("core.py"))
    flagged = [CodeLocation(file_path=core_path, symbol="prime", start_line=9, reason="r")]
    html = render_graphify_html(g, flagged, "x")
    m = DATA_RE.search(html)
    assert m
    data = json.loads(m.group(1))
    assert isinstance(data.get("flagged"), list)
    assert len(data["flagged"]) == 1
    assert "flagged" in html
