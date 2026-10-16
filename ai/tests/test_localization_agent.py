import sys

from ai.workflows.localization_agent import run_localization_agent
from shared.api_contracts.models import InvestigationCreateRequest


def test_agent_returns_bl001_without_langgraph_dep():
    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix",
    )
    locs = run_localization_agent(bug, repo_path="sample_repo/src/tinyroute")
    assert locs and locs[0].file_path.endswith("blueprints.py")


def test_agent_empty_repo_path_returns_empty():
    bug = InvestigationCreateRequest(title="x", description="yzblrmp unknown tokens qqq")
    assert run_localization_agent(bug, repo_path="sample_repo/src/tinyroute") == []


def test_agent_falls_back_without_langgraph(monkeypatch):
    for name in ("langgraph", "langgraph.graph", "langgraph.prebuilt"):
        monkeypatch.setitem(sys.modules, name, None)
    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix",
    )
    locs = run_localization_agent(bug, repo_path="sample_repo/src/tinyroute")
    assert locs and locs[0].file_path.endswith("blueprints.py")


def test_agent_nonexistent_repo_path_returns_empty():
    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix",
    )
    assert run_localization_agent(bug, repo_path="does/not/exist") == []


def test_graph_and_heuristic_paths_agree_on_empty_history(monkeypatch):
    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix",
    )
    graph_result = run_localization_agent(bug, repo_path="sample_repo/src/tinyroute")
    for name in ("langgraph", "langgraph.graph", "langgraph.prebuilt"):
        monkeypatch.setitem(sys.modules, name, None)
    heuristic_result = run_localization_agent(bug, repo_path="sample_repo/src/tinyroute")
    assert [loc.model_dump() for loc in graph_result] == [
        loc.model_dump() for loc in heuristic_result
    ]
    assert graph_result and graph_result[0].file_path.endswith("blueprints.py")
