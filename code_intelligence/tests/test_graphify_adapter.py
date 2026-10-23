"""Tests for the optional Graphify-Labs adapter.

The CLI contract these tests pin was verified against `graphifyy` 0.9.91:

    graphify extract <repo> --code-only --no-cluster --out <DIR>
    graphify cluster-only <DIR> --no-label

On their own those two commands write ``<DIR>/graphify-out/graph.json``,
``GRAPH_REPORT.md`` and ``graph.html``. There is no ``export html <DIR>``
positional form, and ``--global`` must never be passed (it would mutate the
user's global graph).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from code_intelligence.graph import (
    export_graphify_artifacts,
    graphify_adapter,
    graphify_available,
)

requires_cli = pytest.mark.skipif(
    shutil.which("graphify") is None, reason="graphify CLI not installed"
)


def _tiny_repo(root: Path) -> Path:
    repo = root / "repo"
    (repo / "pkg").mkdir(parents=True)
    (repo / "pkg" / "a.py").write_text(
        "import pkg.b\n\n\nclass A:\n    def go(self):\n        return 1\n", encoding="utf-8"
    )
    (repo / "pkg" / "b.py").write_text(
        "from pkg.a import A\n\n\ndef helper():\n    return A()\n", encoding="utf-8"
    )
    return repo


# --------------------------------------------------------------------------- input guards


def test_graphify_adapter_missing_repo_returns_error():
    """Non-existent repo path returns error, not exception."""
    result = export_graphify_artifacts("this/path/does/not/exist")
    assert result.success is False
    assert "does not exist" in result.error


def test_graphify_adapter_file_not_dir_returns_error(tmp_path):
    """A file path (not directory) returns error."""
    file_path = tmp_path / "some_file.py"
    file_path.write_text("print('hello')")
    result = export_graphify_artifacts(str(file_path))
    assert result.success is False
    assert "not a directory" in result.error


def test_graphify_adapter_no_graphify_installed(monkeypatch, tmp_path):
    """A missing CLI is reported, never raised."""
    monkeypatch.setattr(graphify_adapter, "_graphify_available", lambda: False)
    result = export_graphify_artifacts(_tiny_repo(tmp_path), tmp_path / "out")
    assert result.success is False
    assert "not installed" in (result.error or "").lower()


# --------------------------------------------------------------------------- CLI contract


def test_adapter_drives_the_documented_cli(monkeypatch, tmp_path):
    """Pins the real argv.

    The previous implementation passed a positional directory to ``export html``,
    which the CLI does not accept, so a real run always failed after paying for
    extraction.
    """

    repo = _tiny_repo(tmp_path)
    out = tmp_path / "out"
    calls: list[list[str]] = []

    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        out_root = out / "graphify-out"
        out_root.mkdir(parents=True, exist_ok=True)
        if argv[1] == "extract":
            (out_root / "graph.json").write_text(
                '{"nodes": [], "edges": []}', encoding="utf-8"
            )
        else:
            (out_root / "graph.html").write_text("<html></html>", encoding="utf-8")
            (out_root / "GRAPH_REPORT.md").write_text("# report", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, stdout="ok", stderr="")

    monkeypatch.setattr(graphify_adapter, "_graphify_available", lambda: True)
    monkeypatch.setattr(graphify_adapter.subprocess, "run", fake_run)

    result = export_graphify_artifacts(repo, out)

    assert result.success is True, result.error
    assert [call[1] for call in calls] == ["extract", "cluster-only"]

    # --global would merge the repo into the user's global graph: never allowed.
    assert all("--global" not in call for call in calls)

    extract = calls[0]
    assert "--code-only" in extract
    assert "--no-cluster" in extract
    assert extract[extract.index("--out") + 1] == str(out.resolve())
    assert extract[2] == str(repo.resolve())

    cluster = calls[1]
    assert cluster[2] == str(out.resolve())
    # --no-label is what keeps clustering offline: without it graphify consults
    # GEMINI_API_KEY/OPENAI_API_KEY/... and spends real quota when one is present.
    assert "--no-label" in cluster

    assert Path(result.html_path) == out.resolve() / "graphify-out" / "graph.html"
    assert Path(result.report_path).name == "GRAPH_REPORT.md"
    assert Path(result.json_path).name == "graph.json"


def test_adapter_reports_a_nonzero_exit_with_stderr(monkeypatch, tmp_path):
    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 2, stdout="", stderr="boom: no such language")

    monkeypatch.setattr(graphify_adapter, "_graphify_available", lambda: True)
    monkeypatch.setattr(graphify_adapter.subprocess, "run", fake_run)

    result = export_graphify_artifacts(_tiny_repo(tmp_path), tmp_path / "out")

    assert result.success is False
    assert "exit 2" in result.error
    assert "boom: no such language" in result.error


def test_adapter_reports_a_timeout(monkeypatch, tmp_path):
    def fake_run(argv, **kwargs):
        raise subprocess.TimeoutExpired(cmd=argv, timeout=kwargs.get("timeout", 0))

    monkeypatch.setattr(graphify_adapter, "_graphify_available", lambda: True)
    monkeypatch.setattr(graphify_adapter.subprocess, "run", fake_run)

    result = export_graphify_artifacts(_tiny_repo(tmp_path), tmp_path / "out")

    assert result.success is False
    assert "timed out" in (result.error or "").lower()


def test_adapter_reports_missing_artifacts_honestly(monkeypatch, tmp_path):
    """Exit 0 with nothing written is a failure, not a success with null paths."""

    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    monkeypatch.setattr(graphify_adapter, "_graphify_available", lambda: True)
    monkeypatch.setattr(graphify_adapter.subprocess, "run", fake_run)

    result = export_graphify_artifacts(_tiny_repo(tmp_path), tmp_path / "out")

    assert result.success is False
    assert "graph.json" in (result.error or "")
    assert result.html_path is None


# --------------------------------------------------------------------------- real CLI


@requires_cli
def test_adapter_produces_all_three_artifacts(tmp_path):
    repo = _tiny_repo(tmp_path)
    out = tmp_path / "out"

    result = export_graphify_artifacts(repo, out)

    assert result.success is True, result.error
    assert Path(result.html_path).is_file()
    assert Path(result.report_path).name == "GRAPH_REPORT.md"
    assert Path(result.report_path).is_file()
    payload = json.loads(Path(result.json_path).read_text(encoding="utf-8"))
    assert payload["nodes"]
    assert Path(result.html_path).stat().st_size > 1000


@requires_cli
def test_adapter_never_writes_into_the_repository(tmp_path):
    """``--out`` keeps every generated file outside the analysed repository."""
    repo = _tiny_repo(tmp_path)
    before = sorted(path.relative_to(repo).as_posix() for path in repo.rglob("*"))

    result = export_graphify_artifacts(repo, tmp_path / "out")

    assert result.success is True, result.error
    after = sorted(path.relative_to(repo).as_posix() for path in repo.rglob("*"))
    assert after == before


@requires_cli
def test_graphify_available_reports_the_real_cli():
    assert graphify_available() is True
