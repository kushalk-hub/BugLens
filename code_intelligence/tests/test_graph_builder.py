def test_build_graph_indexes_bl001_file():
    from code_intelligence.graph.builder import build_repo_graph
    g = build_repo_graph("sample_repo/src/tinyroute")
    paths = {n.file_path for n in g.nodes if n.kind == "file"}
    assert any(p.endswith("blueprints.py") for p in paths)
    assert any(n.symbol == "register_blueprint" for n in g.nodes if n.kind == "function")


def test_build_graph_ignores_non_python_and_counts_skipped():
    from code_intelligence.graph.builder import build_repo_graph
    g = build_repo_graph("sample_repo")
    assert all(not n.file_path.endswith(".md") for n in g.nodes)
    assert isinstance(g.skipped_files, int)


def test_build_graph_rejects_traversal_escape():
    import pytest

    from code_intelligence.graph.builder import build_repo_graph
    with pytest.raises(ValueError):
        build_repo_graph("../../outside-root")
