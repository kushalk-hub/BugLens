"""Real Graphify-Labs integration (`graphifyy`, https://github.com/Graphify-Labs/graphify).

Runs the ``graphify`` CLI over a repository and returns the three artifacts it
produces:

* ``graph.html`` — interactive browser visualization (embedded in the report)
* ``GRAPH_REPORT.md`` — corpus summary, god nodes, suggested questions
* ``graph.json`` — the full graph, for structured querying

The command contract below was verified against ``graphifyy`` 0.9.91. Note there
is no ``export html <dir>`` form: ``cluster-only`` already regenerates
``graph.html``, so a third step is redundant.

``--no-label`` is deliberate. Without it, ``cluster-only`` calls
``generate_community_labels``, which consults ``GEMINI_API_KEY``/``OPENAI_API_KEY``/
``ANTHROPIC_API_KEY``/``DEEPSEEK_API_KEY``/``MOONSHOT_API_KEY``/``OLLAMA_API_KEY``
and will spend real quota if any is present. With it, the whole pipeline is
offline and deterministic — ``--code-only`` extraction is local AST only — which
is what a demo needs. The cost is community names reading ``Community 0``
instead of a hub-derived name; the visualization is unaffected.

Every failure (CLI absent, non-zero exit, timeout, missing artifact) is returned
as ``GraphifyResult(success=False, error=...)`` and never raised: a graph is a
nice-to-have and must not take down an investigation.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Verified timings on the sample repository: extract ~3.2s, cluster ~1-3s.
# These bounds are generous so a cold cache or a large repo still completes.
EXTRACT_TIMEOUT_SECONDS = 300
CLUSTER_TIMEOUT_SECONDS = 180


@dataclass
class GraphifyResult:
    """Result of running Graphify-Labs on a repository."""

    success: bool
    html_path: str | None = None
    report_path: str | None = None
    json_path: str | None = None
    error: str | None = None
    raw_output: str | None = None


def _graphify_available() -> bool:
    """Check if the Graphify-Labs CLI is available on PATH."""
    return shutil.which("graphify") is not None


def _failed(error: str, transcript: list[str]) -> GraphifyResult:
    return GraphifyResult(
        success=False, error=error, raw_output="\n".join(transcript) or None
    )


def _run_step(
    label: str, argv: list[str], timeout: int, transcript: list[str]
) -> GraphifyResult | None:
    """Run one subcommand. Return ``None`` on success, a failure result otherwise."""

    try:
        completed = subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return _failed(f"graphify {label} timed out after {timeout}s", transcript)
    except FileNotFoundError:
        return _failed(
            "Graphify-Labs CLI not installed: the 'graphify' executable was not found "
            "in PATH.",
            transcript,
        )
    except OSError as exc:
        return _failed(f"graphify {label} could not start: {exc}", transcript)

    transcript.append(f"$ {' '.join(argv)}\n{completed.stdout or ''}{completed.stderr or ''}")
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        return _failed(
            f"graphify {label} failed with exit {completed.returncode}: {detail[-500:]}",
            transcript,
        )
    return None


def _run_graphify(repo_path: Path, output_dir: Path) -> GraphifyResult:
    """Run extraction then clustering, and verify the three artifacts."""

    out_root = output_dir / "graphify-out"
    html_path = out_root / "graph.html"
    report_path = out_root / "GRAPH_REPORT.md"
    json_path = out_root / "graph.json"

    transcript: list[str] = []
    steps = [
        (
            "extract",
            [
                "graphify",
                "extract",
                str(repo_path),
                "--code-only",  # local AST only: no API key, no LLM
                "--no-cluster",  # clustering happens in the dedicated step
                "--out",
                str(output_dir),
            ],
            EXTRACT_TIMEOUT_SECONDS,
        ),
        (
            "cluster-only",
            [
                "graphify",
                "cluster-only",
                str(output_dir),
                "--no-label",  # deterministic, and never spends LLM quota
            ],
            CLUSTER_TIMEOUT_SECONDS,
        ),
    ]

    for label, argv, timeout in steps:
        failure = _run_step(label, argv, timeout, transcript)
        if failure is not None:
            return failure

    missing = [
        name
        for name, path in (
            ("graph.json", json_path),
            ("GRAPH_REPORT.md", report_path),
            ("graph.html", html_path),
        )
        if not path.is_file()
    ]
    if missing:
        return _failed(
            "graphify reported success but produced no "
            + ", ".join(missing)
            + f" in {out_root}.",
            transcript,
        )

    return GraphifyResult(
        success=True,
        html_path=str(html_path),
        report_path=str(report_path),
        json_path=str(json_path),
        raw_output="\n".join(transcript),
    )


def export_graphify_artifacts(
    repo_path: str | Path,
    output_dir: str | Path = "graphify-out",
) -> GraphifyResult:
    """Run Graphify-Labs on a repository and return paths to the 3 artifact files.

    Args:
        repo_path: Path to the repository to analyze.
        output_dir: Directory Graphify writes into (created if needed). Graphify
            always nests its own ``graphify-out/`` inside it, and nothing is
            written into ``repo_path``.

    Returns:
        ``GraphifyResult`` with ``success`` and artifact paths, or ``error``.

    Consumers: the report embeds ``html_path`` in an iframe, an agent can read
    ``json_path`` for structured queries, and ``report_path`` holds the highlights.
    """

    repo_path = Path(repo_path)
    output_dir = Path(output_dir)

    if not repo_path.exists():
        return GraphifyResult(
            success=False, error=f"Repository path does not exist: {repo_path}"
        )
    if not repo_path.is_dir():
        return GraphifyResult(
            success=False, error=f"Repository path is not a directory: {repo_path}"
        )
    if not _graphify_available():
        return GraphifyResult(
            success=False,
            error="Graphify-Labs not installed. Install with: pip install graphifyy",
        )

    repo_path = repo_path.resolve()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    return _run_graphify(repo_path, output_dir)


def load_graphify_json(json_path: str | Path) -> dict[str, Any] | None:
    """Load and parse the Graphify JSON output for LLM consumption."""
    try:
        with open(json_path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def graphify_available() -> bool:
    """Public check if Graphify-Labs is available."""
    return _graphify_available()
