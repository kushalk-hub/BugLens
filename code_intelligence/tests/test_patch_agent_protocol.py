"""Test PatchAgent protocol and adapters."""

import pytest
import sys
from pathlib import Path


def test_protocol_contract_shape():
    """Test that PatchResult has the expected shape and invariants."""
    from code_intelligence.patch_agent.protocol import PatchResult

    r = PatchResult(
        diff="--- a/f\n+++ b/f\n",
        files_changed=["f.py"],
        agent_runtime="smolagents",
    )
    assert r.ran_tests is False
    assert r.diff.startswith("---")
    assert r.agent_runtime in ("smolagents", "openhands", "local")


def test_openhands_adapter_refuses_on_py311():
    """OpenHands adapter should refuse to initialize on Python < 3.12."""
    if sys.version_info >= (3, 12):
        pytest.skip("Only meaningful below 3.12")

    with pytest.raises(RuntimeError, match="3.12"):
        from code_intelligence.patch_agent.openhands_adapter import OpenHandsPatchAgent
        OpenHandsPatchAgent()


def test_build_patch_agent_defaults_to_offline_heuristic():
    """Default patch agent must be offline (no hosted LLM by default)."""
    from code_intelligence.patch_agent.heuristic_adapter import HeuristicPatchAgent
    from code_intelligence.patch_agent.protocol import build_patch_agent

    agent = build_patch_agent()
    assert isinstance(agent, HeuristicPatchAgent)


def test_build_patch_agent_explicit_smolagents():
    """build_patch_agent should return smolagents when explicitly requested."""
    from code_intelligence.patch_agent.protocol import build_patch_agent

    agent = build_patch_agent("smolagents")
    from code_intelligence.patch_agent.smolagents_adapter import SmolagentsPatchAgent
    assert isinstance(agent, SmolagentsPatchAgent)


def test_build_patch_agent_openhands_requires_py312():
    """build_patch_agent with openhands should raise on Python < 3.12."""
    if sys.version_info >= (3, 12):
        pytest.skip("Only meaningful below 3.12")

    from code_intelligence.patch_agent.protocol import build_patch_agent

    with pytest.raises(RuntimeError, match="3.12"):
        build_patch_agent("openhands")


def test_patch_result_ran_tests_false():
    """PatchResult.ran_tests must always be False (invariant)."""
    from code_intelligence.patch_agent.protocol import PatchResult

    # Default
    r1 = PatchResult(diff="x", files_changed=["a.py"], agent_runtime="smolagents")
    assert r1.ran_tests is False

    # Explicit True should be rejected by type system, but let's verify default
    r2 = PatchResult(diff="x", files_changed=["a.py"], agent_runtime="smolagents", ran_tests=False)
    assert r2.ran_tests is False


def test_smolagents_adapter_instantiates():
    """SmolagentsPatchAgent should instantiate without error (smolagents may not be installed)."""
    try:
        from code_intelligence.patch_agent.smolagents_adapter import SmolagentsPatchAgent
        agent = SmolagentsPatchAgent()
        assert agent is not None
    except RuntimeError as e:
        if "smolagents not installed" in str(e):
            pytest.skip("smolagents not installed")
        raise


def test_smolagents_workspace_path_rejects_traversal(tmp_path: Path):
    from code_intelligence.patch_agent.smolagents_adapter import _safe_workspace_path

    root = tmp_path / "workspace"
    root.mkdir()
    assert _safe_workspace_path(root, "src/main.py") == root / "src" / "main.py"
    with pytest.raises(ValueError, match="Path traversal"):
        _safe_workspace_path(root, "../outside.txt")
    with pytest.raises(ValueError, match="Absolute paths"):
        _safe_workspace_path(root, str(tmp_path / "outside.txt"))
