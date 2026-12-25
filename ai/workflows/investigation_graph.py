"""Deterministic offline investigation planning."""

import re

from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    Hypothesis,
    InvestigationCreateRequest,
    InvestigationPlan,
    InvestigationStep,
)
from shared.enums.status import StepStatus

_IGNORED_TERMS = {
    "about",
    "after",
    "also",
    "been",
    "from",
    "into",
    "may",
    "might",
    "that",
    "the",
    "this",
    "with",
}
_STACK_TRACE_PLACEHOLDERS = {"n/a", "none", "not provided"}


def _provided_stack_trace(value: str | None) -> str | None:
    if value is None:
        return None
    content = value.strip()
    if not content or content.casefold() in _STACK_TRACE_PLACEHOLDERS:
        return None
    return content


def _terms(text: str) -> set[str]:
    return {
        term
        for term in re.findall(r"[a-z0-9]{3,}", text.casefold())
        if term not in _IGNORED_TERMS
    }


def _location_description(location: CodeLocation) -> str:
    description = location.file_path
    if location.symbol:
        description += f" ({location.symbol})"
    if location.start_line is not None and location.end_line is not None:
        description += f", lines {location.start_line}-{location.end_line}"
    elif location.start_line is not None:
        description += f", line {location.start_line}"
    elif location.end_line is not None:
        description += f", through line {location.end_line}"
    return description


def _make_steps(
    bug: InvestigationCreateRequest,
    history_matches: list[HistoryMatch],
    code_locations: list[CodeLocation],
) -> list[InvestigationStep]:
    stack_trace = _provided_stack_trace(bug.stack_trace)
    names = [
        (
            "Reproduce the reported behavior using the provided steps"
            if bug.repro_steps
            else "Clarify and reproduce the reported behavior"
        ),
        (
            "Trace the supplied stack trace to identify the failing execution path"
            if stack_trace
            else "Trace the execution path related to the reported behavior"
        ),
        (
            "Inspect supplied candidate code locations against the reported behavior"
            if code_locations
            else "Locate code associated with the reported behavior"
        ),
        (
            "Compare supplied historical matches with the current report"
            if history_matches
            else "Search available history for similar reports"
        ),
        "Run relevant tests after identifying a candidate explanation",
    ]
    return [InvestigationStep(name=name, status=StepStatus.PENDING) for name in names]


def heuristic_plan(
    bug: InvestigationCreateRequest,
    history_matches: list[HistoryMatch] | None = None,
    code_locations: list[CodeLocation] | None = None,
) -> InvestigationPlan:
    """Build an ordered plan from the report and only the evidence supplied by the caller."""
    histories = history_matches or []
    locations = code_locations or []
    stack_trace = _provided_stack_trace(bug.stack_trace)
    context = " ".join(
        (bug.title, bug.description, bug.repro_steps or "", stack_trace or "")
    )
    context_terms = _terms(context)

    facts = [
        f"User-reported issue: {bug.title}",
        f"User-reported details: {bug.description}",
    ]
    if bug.repro_steps:
        facts.append(f"User-provided reproduction steps: {bug.repro_steps}")
    if stack_trace:
        facts.append("The user supplied a stack trace; it has not been independently verified.")
    facts.extend(
        f"Supplied history evidence includes record ID '{match.record_id}' titled '{match.title}'."
        for match in histories
    )
    facts.extend(
        f"Supplied code-location evidence lists candidate '{_location_description(location)}'."
        for location in locations
    )

    ranked_hypotheses: list[tuple[int, float, int, Hypothesis]] = []
    order = 0
    for match in histories:
        evidence_terms = _terms(
            " ".join((match.title, match.snippet, " ".join(match.affected_files)))
        )
        ranked_hypotheses.append(
            (
                len(context_terms & evidence_terms),
                match.score,
                order,
                Hypothesis(
                    statement=(
                        "The report may share a pattern with the supplied history match "
                        f"'{match.title}' (record ID '{match.record_id}')."
                    )
                ),
            )
        )
        order += 1

    for location in locations:
        evidence_terms = _terms(
            " ".join((location.file_path, location.symbol or "", location.reason))
        )
        ranked_hypotheses.append(
            (
                len(context_terms & evidence_terms),
                0.0,
                order,
                Hypothesis(
                    statement=(
                        "The reported behavior may involve supplied candidate code location "
                        f"'{_location_description(location)}'."
                    )
                ),
            )
        )
        order += 1

    ranked_hypotheses.sort(key=lambda candidate: (-candidate[0], -candidate[1], candidate[2]))
    unknowns = [
        "The root cause has not been independently verified.",
        "No test results were supplied to the planner; test outcomes remain unknown.",
    ]
    if not histories:
        unknowns.append("No history matches were supplied; related prior incidents remain unknown.")
    if not locations:
        unknowns.append(
            "No code locations were supplied; affected files and symbols remain unknown."
        )

    return InvestigationPlan(
        facts=facts,
        hypotheses=[candidate[3] for candidate in ranked_hypotheses],
        steps=_make_steps(bug, histories, locations),
        unknowns=unknowns,
    )


def run_investigation(
    bug: InvestigationCreateRequest,
    history_matches: list[HistoryMatch] | None = None,
    code_locations: list[CodeLocation] | None = None,
    *,
    planner: object | None = None,
) -> InvestigationPlan:
    """Produce a plan, preferring an optional ``planner`` then falling back.

    ``planner`` is any callable ``(bug, history_matches, code_locations)`` that
    returns an :class:`InvestigationPlan` or ``None`` (e.g. the LLM planner from
    :func:`ai.llm.fallback.get_fallback_planner`, which also records *why* it fell
    back). If it is absent, returns ``None``, or raises, the deterministic
    :func:`heuristic_plan` is used instead, so a planning request never fails on
    account of the model.
    """

    if planner is not None:
        try:
            candidate = planner(bug, history_matches or [], code_locations or [])
        except Exception:  # noqa: BLE001 - any planner failure falls back to heuristic
            candidate = None
        if isinstance(candidate, InvestigationPlan):
            return candidate

    return heuristic_plan(bug, history_matches, code_locations)
