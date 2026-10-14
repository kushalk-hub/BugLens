def test_three_tools_end_to_end_on_tinyroute():
    from code_intelligence.graph.tools import (
        build_graph_tool,
        query_symbols_tool,
        rank_candidates_tool,
    )

    g = build_graph_tool("sample_repo/src/tinyroute")
    hits = query_symbols_tool(g, "register_blueprint")
    assert any(h.symbol == "register_blueprint" for h in hits)
    ranked = rank_candidates_tool("Child prefix lost", "register_blueprint /shop/items", g)
    assert ranked[0].file_path.endswith("blueprints.py")


def test_query_symbols_tool_caps_at_top_k():
    from code_intelligence.graph.tools import build_graph_tool, query_symbols_tool

    g = build_graph_tool("sample_repo/src/tinyroute")
    hits = query_symbols_tool(g, "e", top_k=2)
    assert len(hits) == 2
    assert all(h.reason == "symbol match: e" for h in hits)


def test_query_symbols_tool_invalid_regex_falls_back_to_substring():
    from code_intelligence.graph.tools import build_graph_tool, query_symbols_tool

    g = build_graph_tool("sample_repo/src/tinyroute")
    assert query_symbols_tool(g, "(") == []
    assert query_symbols_tool(g, "", top_k=5) == []


def test_rank_candidates_tool_empty_graph_returns_empty():
    from code_intelligence.graph.models import RepoGraph
    from code_intelligence.graph.tools import rank_candidates_tool

    assert (
        rank_candidates_tool("Child prefix lost", "register_blueprint /shop/items", RepoGraph())
        == []
    )


def test_rank_candidates_tool_history_files_boost_ranking():
    from code_intelligence.graph.tools import build_graph_tool, rank_candidates_tool

    g = build_graph_tool("sample_repo/src/tinyroute")
    ranked = rank_candidates_tool(
        "Child prefix lost",
        "register_blueprint /shop/items",
        g,
        history_files=["sample_repo/src/tinyroute/app.py"],
    )
    assert ranked[0].file_path.endswith("app.py")
    assert "hint" in ranked[0].reason.lower()
