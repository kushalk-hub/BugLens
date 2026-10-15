"""Evidence extraction for investigation reports.

Combines code locations, test runs, and history matches into structured evidence.
"""

from __future__ import annotations

from shared.api_contracts.models import (
    CodeEvidence,
    CodeLocation,
    TestRun,
    HistoryMatch,
    InvestigationCreateRequest,
)


def _summarize_locations(locations: list[CodeLocation]) -> str:
    """Generate summary text for code locations."""
    if not locations:
        return "No code locations identified."
    
    count = len(locations)
    symbols = [loc.symbol for loc in locations if loc.symbol]
    files = list({loc.file_path for loc in locations})
    
    parts = [f"{len(locations)} code location{'s' if len(locations) != 1 else ''}"]
    if symbols:
        symbols_str = ", ".join(symbols[:3])
        if len(symbols) > 3:
            symbols_str += f" and {len(symbols) - 3} more"
        parts.append(f"symbols: {symbols_str}")
    if files:
        files_str = ", ".join(files[:2])
        if len(files) > 2:
            files_str += f" and {len(files) - 2} more"
        parts.append(f"files: {files_str}")
    
    return "; ".join(parts)


def _summarize_tests(test_runs: list) -> str:
    """Generate summary text for test runs."""
    if not test_runs:
        return "No tests were run."
    
    total_passed = sum(r.passed or 0 for r in test_runs)
    total_failed = sum(r.failed or 0 for r in test_runs)
    total_skipped = sum(r.skipped or 0 for r in test_runs)
    total = total_passed + total_failed + total_skipped
    
    parts = [f"{total} test{'s' if total != 1 else ''} run"]
    if total_passed:
        parts.append(f"{total_passed} PASSED")
    if total_failed:
        parts.append(f"{total_failed} FAILED")
    if total_skipped:
        parts.append(f"{total_skipped} SKIPPED")
    
    return "; ".join(parts)


def _summarize_history(matches: list) -> str:
    """Generate summary text for history matches."""
    if not matches:
        return "No historical matches found."
    
    return f"{len(matches)} historical match{'es' if len(matches) != 1 else ''} found."


def extract_evidence(
    code_locations: list,
    test_runs: list,
    bug_request,
    history_matches: list,
) -> "CodeEvidence":
    """
    Extract structured evidence from investigation components.
    
    Args:
        code_locations: List of CodeLocation objects
        test_runs: List of TestRun objects
        bug_request: The original InvestigationCreateRequest
        history_matches: List of HistoryMatch objects
    
    Returns:
        CodeEvidence with structured evidence and summary
    """
    from shared.api_contracts.models import CodeEvidence
    
    summary_parts = []
    
    if code_locations:
        summary_parts.append(_summarize_locations(code_locations))
    else:
        summary_parts.append("No code locations identified.")
    
    if test_runs:
        summary_parts.append(_summarize_tests(test_runs))
    else:
        summary_parts.append("No tests were run.")
    
    if history_matches:
        summary_parts.append(_summarize_history(history_matches))
    else:
        summary_parts.append("No historical matches found.")
    
    summary = ". ".join(summary_parts)
    
    return CodeEvidence(
        code_locations=list(code_locations),
        test_runs=list(test_runs),
        history_matches=list(history_matches),
        summary=summary,
    )