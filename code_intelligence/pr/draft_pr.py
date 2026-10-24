"""Draft PR creation — approval-gated, evidence-carrying, never merged."""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from code_intelligence.change_impact.models import ImpactReport
from shared.api_contracts.models import TestRun, CodeLocation


@dataclass(frozen=True)
class DraftPRResult:
    """Result of opening a draft PR."""
    pr_url: str
    pr_number: int
    draft: bool = True
    merged: bool = False


def build_pr_body(
    *,
    bug: str,
    locations: list[CodeLocation],
    baseline: Optional[TestRun],
    candidate: Optional[TestRun],
    impact: Optional[ImpactReport],
    risks: list[str],
    limitations: list[str],
) -> str:
    """
    Build the PR body markdown carrying all evidence.

    The PR is ALWAYS opened as a draft. BugLens never merges.
    """
    parts = [
        "# BugLens Draft PR — AI-Generated Fix Candidate",
        "",
        "**This PR is a draft and will never be merged by BugLens.**",
        "A human reviewer must approve before any merge.",
        "",
        "---",
        "",
        "## Bug Report",
        f"{bug}",
        "",
        "## Evidence",
    ]

    # Code locations
    if locations:
        parts.append("### Located Code")
        parts.append("")
        parts.append("| File | Symbol | Lines | Reason |")
        parts.append("|------|--------|-------|--------|")
        for loc in locations:
            sym = loc.symbol or "—"
            lines = f"{loc.start_line}-{loc.end_line}" if loc.start_line else "—"
            parts.append(f"| `{loc.file_path}` | {sym} | {lines} | {loc.reason} |")
        parts.append("")

    # Baseline test run
    if baseline:
        parts.append("### Baseline Test Run (Buggy Revision)")
        parts.append(f"- **Command:** `{baseline.command}`")
        parts.append(f"- **Commit:** `{baseline.commit_sha[:8]}`")
        parts.append(f"- **Outcome:** {baseline.outcome.value}")
        if baseline.exit_code is not None:
            parts.append(f"- **Exit Code:** {baseline.exit_code}")
        if baseline.passed is not None:
            parts.append(f"- **Passed:** {baseline.passed}, **Failed:** {baseline.failed}, **Skipped:** {baseline.skipped}")
        parts.append("")

    # Candidate test run
    if candidate:
        parts.append("### Candidate Test Run (Fixed Revision)")
        parts.append(f"- **Command:** `{candidate.command}`")
        parts.append(f"- **Commit:** `{candidate.commit_sha[:8]}`")
        parts.append(f"- **Outcome:** {candidate.outcome.value}")
        if candidate.exit_code is not None:
            parts.append(f"- **Exit Code:** {candidate.exit_code}")
        if candidate.passed is not None:
            parts.append(f"- **Passed:** {candidate.passed}, **Failed:** {candidate.failed}, **Skipped:** {candidate.skipped}")
        parts.append("")

    # Per-test outcome diff
    if baseline and candidate and baseline.per_test and candidate.per_test:
        parts.append("### Per-Test Outcome Comparison")
        parts.append("")
        parts.append("| Test | Baseline | Candidate |")
        parts.append("|------|----------|-----------|")
        base_map = {t.node_id: t.status for t in baseline.per_test}
        cand_map = {t.node_id: t.status for t in candidate.per_test}
        all_nodes = set(base_map.keys()) | set(cand_map.keys())
        for node in sorted(all_nodes):
            base = base_map.get(node, "—")
            cand = cand_map.get(node, "—")
            status = "🟢" if cand == "passed" else "🔴" if cand == "failed" else "🟡" if cand == "skipped" else "⚪"
            parts.append(f"| {node} | {base} | {cand} {status} |")
        parts.append("")

    # Impact report
    if impact:
        parts.append("## Change Impact Analysis")
        parts.append("")
        if impact.direct:
            parts.append("### Direct Impact (Depth 1)")
            parts.append("| Source | Target | Edge Type | Provenance | Confidence |")
            parts.append("|--------|--------|-----------|------------|------------|")
            for e in impact.direct:
                parts.append(f"| {e.src} | {e.dst} | {e.edge_type} | {e.source} | {e.confidence:.2f} |")
            parts.append("")
        if impact.transitive:
            parts.append("### Transitive Impact (Depth 2+)")
            parts.append("| Source | Target | Edge Type | Provenance | Confidence | Depth |")
            parts.append("|--------|--------|-----------|------------|------------|-------|")
            for e in impact.transitive:
                parts.append(f"| {e.src} | {e.dst} | {e.edge_type} | {e.source} | {e.confidence:.2f} | {e.depth} |")
            parts.append("")
        if impact.affected_tests:
            parts.append("### Affected Tests")
            for t in impact.affected_tests:
                parts.append(f"- `{t}`")
            parts.append("")

        # Mandatory disclaimer
        parts.append(f"> ⚠️ **{impact.disclaimer}**")
        parts.append("")

    # Risks
    if risks:
        parts.append("## Risks")
        for risk in risks:
            parts.append(f"- {risk}")
        parts.append("")

    # Limitations
    if limitations:
        parts.append("## Limitations")
        for lim in limitations:
            parts.append(f"- {lim}")
        parts.append("")

    # Footer
    parts.extend([
        "---",
        "",
        "*This PR was generated by BugLens AI. It carries full evidence for human review.*",
        "*BugLens never merges or deploys automatically.*",
    ])

    return "\n".join(parts)


def open_draft_pr(
    target_repo: str,
    branch: str,
    title: str,
    body: str,
    patch_path: str,
) -> DraftPRResult:
    """
    Open a draft PR on GitHub using `gh` CLI.

    The PR is ALWAYS opened with `--draft` flag. BugLens never merges.
    """
    # Apply patch to a temp branch
    with tempfile.TemporaryDirectory() as tmpdir:
        repo_path = Path(tmpdir) / "repo"
        # Clone target repo
        result = subprocess.run(
            ["git", "clone", target_repo, str(repo_path)],
            capture_output=True, text=True, check=True,
        )

        # Apply patch
        result = subprocess.run(
            ["git", "apply", patch_path],
            cwd=repo_path, capture_output=True, text=True, check=True,
        )

        # Create branch
        result = subprocess.run(
            ["git", "checkout", "-b", branch],
            cwd=repo_path, capture_output=True, text=True, check=True,
        )

        # Commit changes
        result = subprocess.run(
            ["git", "add", "-A"],
            cwd=repo_path, capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            ["git", "commit", "-m", f"BugLens AI fix: {title}"],
            cwd=repo_path, capture_output=True, text=True, check=True,
        )

        # Push branch
        result = subprocess.run(
            ["git", "push", "origin", branch],
            cwd=repo_path, capture_output=True, text=True, check=True,
        )

        # Create draft PR
        result = subprocess.run(
            ["gh", "pr", "create", "--draft", "--title", title, "--body", body, "--base", "main", "--head", branch],
            cwd=repo_path, capture_output=True, text=True, check=True,
        )

        # Parse PR URL and number from output
        output = result.stdout.strip()
        pr_url = ""
        pr_number = 0
        for line in output.split("\n"):
            if "github.com" in line and "/pull/" in line:
                pr_url = line.strip()
                # Extract PR number
                import re
                match = re.search(r"/pull/(\d+)", line)
                if match:
                    pr_number = int(match.group(1))
                break

    return DraftPRResult(
        pr_url=pr_url,
        pr_number=pr_number,
        draft=True,
        merged=False,
    )
