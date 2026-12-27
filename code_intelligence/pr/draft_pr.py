"""Draft PR creation — approval-gated, evidence-carrying, never merged."""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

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
        f"## Bug Report",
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


class DraftPRExecutionError(RuntimeError):
    """Redacted error raised when GitHub draft PR creation fails.

    Never carries subprocess stdout/stderr, command lines or token values.
    """


def validate_target_repo(target_repo: str) -> str:
    """Allow only GitHub ``owner/repo`` HTTPS targets (optional allowlist)."""
    import os
    import re

    cleaned = target_repo.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    match = re.fullmatch(
        r"https://github\.com/(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)",
        cleaned,
    )
    if not match:
        raise ValueError("Only https://github.com/<owner>/<repo> target repositories are allowed.")
    slug = f"{match.group('owner')}/{match.group('repo')}"
    allowlist = os.getenv("BUGLENS_DRAFT_PR_ALLOWED_REPOS", "").strip()
    if not allowlist:
        raise ValueError("A GitHub repository allowlist must be configured.")
    allowed = {x.strip().lower() for x in allowlist.split(",") if x.strip()}
    if slug.lower() not in allowed:
        raise ValueError("Target repository is not in the configured allowlist.")
    return slug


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
    Git authentication uses a process-scoped temporary git config (never
    ``--global``), and no subprocess output is echoed back to API clients.
    """
    import os
    import re

    slug = validate_target_repo(target_repo)
    if not re.fullmatch(r"buglens/[A-Za-z0-9._-]+", branch):
        raise ValueError("Invalid branch name.")
    patch_file = Path(patch_path).resolve()
    if not patch_file.is_file() or patch_file.stat().st_size > 1_048_576:
        raise ValueError("Patch file is unavailable or exceeds the 1 MiB limit.")
    patch_text = patch_file.read_text(encoding="utf-8")
    if not patch_text or not patch_text.endswith("\n") or "diff --git " not in patch_text:
        raise ValueError("Patch must be a non-empty unified diff with a final newline.")

    env = os.environ.copy()
    # GH_TOKEN/GITHUB_TOKEN enable non-interactive auth in CI/containers.
    token = (env.get("GH_TOKEN") or env.get("GITHUB_TOKEN") or "").strip()
    if token and not env.get("GH_TOKEN"):
        env["GH_TOKEN"] = token

    def run(cmd: list[str], *, cwd: Path | None = None, check: bool = True):
        # Redact any token from captured output before it can enter an exception.
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=300
        )
        if check and result.returncode != 0:
            raise DraftPRExecutionError(
                f"GitHub operation failed ({cmd[0]} {cmd[1] if len(cmd) > 1 else ''}, exit {result.returncode})."
            )
        return result

    with tempfile.TemporaryDirectory() as tmpdir:
        repo_path = Path(tmpdir) / "repo"
        # Isolated git config file; no modification of the global/home git config.
        git_config = Path(tmpdir) / "gitconfig"
        env["GIT_CONFIG_GLOBAL"] = str(git_config)
        env["GIT_TERMINAL_PROMPT"] = "0"
        if token:
            # Reads GH_TOKEN from env on demand; token never written to disk or URL.
            helper = '!f() { echo "username=x-access-token"; echo "password=$GH_TOKEN"; }; f'
            subprocess.run(
                ["git", "config", "--file", str(git_config), "credential.helper", helper],
                capture_output=True, text=True, env=env, timeout=30, check=False,
            )
        subprocess.run(
            ["git", "config", "--file", str(git_config), "user.email", "buglens-bot@users.noreply.github.com"],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        subprocess.run(
            ["git", "config", "--file", str(git_config), "user.name", "BugLens Bot"],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )

        # Clone target repo (prefer gh for private repos / token auth, fall back to git clone).
        cloned = False
        if token:
            r = run(["gh", "repo", "clone", slug, str(repo_path)], check=False)
            cloned = (r.returncode == 0)
        if not cloned:
            run(["git", "clone", f"https://github.com/{slug}.git", str(repo_path)])

        run(["git", "apply", "--check", str(patch_file)], cwd=repo_path)
        run(["git", "apply", str(patch_file)], cwd=repo_path)
        run(["git", "diff", "--check"], cwd=repo_path)
        run(["git", "checkout", "-b", branch], cwd=repo_path)
        run(["git", "add", "-A"], cwd=repo_path)
        run(["git", "commit", "-m", f"BugLens AI fix: {title}"], cwd=repo_path)
        run(["git", "push", "origin", branch], cwd=repo_path)

        result = run(
            ["gh", "pr", "create", "--draft", "--title", title, "--body", body, "--base", "main", "--head", branch],
            cwd=repo_path,
        )

        output = result.stdout.strip()
        pr_url = ""
        pr_number = 0
        for line in output.split("\n"):
            if "github.com" in line and "/pull/" in line:
                pr_url = line.strip()
                match = re.search(r"/pull/(\d+)", line)
                if match:
                    pr_number = int(match.group(1))
                break
        if not pr_url or not pr_number:
            raise DraftPRExecutionError("GitHub did not return a draft PR URL.")

    return DraftPRResult(
        pr_url=pr_url,
        pr_number=pr_number,
        draft=True,
        merged=False,
    )
