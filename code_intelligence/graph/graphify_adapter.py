"""Optional Graphify-Labs integration for demo visualization.

Runs `graphify` CLI on a repository and returns paths to the 3 artifact files:
- graph.html: interactive browser visualization
- GRAPH_REPORT.md: highlights, key concepts, suggested questions
- graph.json: full graph for LLM querying

Gracefully falls back if Graphify-Labs is not installed or fails.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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
    """Check if Graphify-Labs CLI is available."""
    return shutil.which("graphify") is not None


def _run_graphify(repo_path: Path, output_dir: Path) -> GraphifyResult:
    """Run Graphify-Labs on the repository."""
    try:
        # Run graphify extract with output directory
        # Graphify creates a graphify-out/ subdirectory in the output directory
        result = subprocess.run(
            ["graphify", "extract", str(repo_path), "--output", str(output_dir), "--code-only"],
            capture_output=True,
            text=True,
            timeout=180,  # 3-minute timeout for extraction
        )

        if result.returncode != 0:
            return GraphifyResult(
                success=False,
                error=f"Graphify exited with code {result.returncode}: {result.stderr}",
                raw_output=result.stdout + result.stderr,
            )

        # Graphify creates a graphify-out/ subdirectory
        graphify_out = output_dir / "graphify-out"
        
        # Run cluster-only to generate report
        cluster_result = subprocess.run(
            ["graphify", "cluster-only", str(output_dir)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if cluster_result.returncode != 0:
            return GraphifyResult(
                success=False,
                error=f"Graphify cluster-only failed: {cluster_result.stderr}",
                raw_output=cluster_result.stdout + cluster_result.stderr,
            )

        # Export HTML - must run from output_dir
        export_result = subprocess.run(
            ["graphify", "export", "html", str(output_dir)],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(output_dir),  # Run from output_dir so graph.html is created there
        )
        if export_result.returncode != 0:
            return GraphifyResult(
                success=False,
                error=f"Graphify export html failed: {export_result.stderr}",
                raw_output=export_result.stdout + export_result.stderr,
            )

        # Graphify creates files in graphify-out/ subdirectory
        graphify_out = output_dir / "graphify-out"
        
        # Verify expected output files exist
        html_path = output_dir / "graph.html"  # Export creates in output_dir when run from there
        if not html_path.exists():
            # Fallback: check graphify-out/
            html_path = graphify_out / "graph.html"
        report_path = graphify_out / "GRAPH_REPORT.md"
        json_path = graphify_out / "graph.json"

        missing = []
        for p, name in [
            (html_path, "graph.html"),
            (report_path, "GRAPH_REPORT.md"),
            (json_path, "graph.json"),
        ]:
            if not p.exists():
                missing.append(name)

        if missing:
            return GraphifyResult(
                success=False,
                error=f"Graphify completed but missing output files: {', '.join(missing)}",
                raw_output=result.stdout,
            )

        return GraphifyResult(
            success=True,
            html_path=str(html_path),
            report_path=str(report_path),
            json_path=str(json_path),
            raw_output=result.stdout,
        )

    except subprocess.TimeoutExpired:
        return GraphifyResult(
            success=False,
            error="Graphify timed out after 120 seconds",
            raw_output=None,
        )
    except FileNotFoundError:
        return GraphifyResult(
            success=False,
            error="Graphify-Labs CLI not found (not installed or not in PATH)",
            raw_output=None,
        )
    except Exception as e:
        return GraphifyResult(
            success=False,
            error=f"Unexpected error running Graphify: {type(e).__name__}: {e}",
            raw_output=None,
        )


def export_graphify_artifacts(
    repo_path: str | Path,
    output_dir: str | Path = "graphify-out",
) -> GraphifyResult:
    """
    Run Graphify-Labs on a repository and return paths to the 3 artifact files.

    Args:
        repo_path: Path to the repository to analyze
        output_dir: Directory where Graphify outputs will be written (created if needed)

    Returns:
        GraphifyResult with success flag and paths to artifacts, or error info.

    The result can be used by:
    - Frontend: embed `html_path` in an iframe for interactive visualization
    - LLM agent: read `json_path` for structured graph querying
    - Human: read `report_path` for highlights and suggested questions

    Falls back gracefully if Graphify-Labs is not installed or fails.
    """
    repo_path = Path(repo_path).resolve()
    output_dir = Path(output_dir).resolve()

    # Validate repo path exists
    if not repo_path.exists():
        return GraphifyResult(
            success=False,
            error=f"Repository path does not exist: {repo_path}",
        )

    if not repo_path.is_dir():
        return GraphifyResult(
            success=False,
            error=f"Repository path is not a directory: {repo_path}",
        )

    # Check if graphify is available
    if not _graphify_available():
        return GraphifyResult(
            success=False,
            error="Graphify-Labs not installed. Install with: pip install graphify",
        )

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    return _run_graphify(repo_path, output_dir)


def load_graphify_json(json_path: str | Path) -> dict[str, Any] | None:
    """Load and parse the Graphify JSON output for LLM consumption."""
    try:
        with open(json_path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def graphify_available() -> bool:
    """Public check if Graphify-Labs is available."""
    return _graphify_available()