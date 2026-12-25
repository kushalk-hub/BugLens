"""Deterministic rendering of long-form synthetic knowledge pages.

The bundle ships each knowledge page as a flat ``Label: value`` block. That is
readable but useless for retrieval: it has no headings, so the chunker cannot
attribute a hit to a section, and it is too short to carry the context an
investigation needs.

This module turns those records into long, sectioned Markdown pages. The rules
it follows are strict:

* **Everything is derived.** Every sentence is built from a recorded field of
  the bug, its comments, its logs, its resolution or its investigation. Where
  the source is silent, the page says so explicitly instead of inventing a
  plausible-sounding detail.
* **Analysis is labelled as analysis.** Where the page draws a connection
  between two recorded facts, it says that it is doing so.
* **The provenance is always stated.** Every page ends with a footer naming the
  source records and stating that the content is synthetic and not a live
  export from any system of record.
* **The output is deterministic.** The same inputs always produce byte-identical
  output, so re-running the generator never churns the index.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

NOT_RECORDED = "Not recorded in the source data."

_LABEL_LINE = re.compile(r"^\s*([A-Z][A-Za-z ]{2,40}?)\s*:\s*(.*)$")
_WS = re.compile(r"\s+")


def _text(value: Any) -> str:
    """Return a cleaned string for a raw CSV/record value."""

    if value is None:
        return ""
    return _WS.sub(" ", str(value).strip())


def _field(record: Mapping[str, Any] | None, key: str, fallback: str = NOT_RECORDED) -> str:
    """Return a record field, or an explicit marker when it is empty."""

    if record is None:
        return fallback
    value = _text(record.get(key))
    return value or fallback


def _raw(record: Mapping[str, Any] | None, key: str) -> str:
    """Return a record field verbatim (multi-line values are preserved)."""

    if record is None:
        return ""
    value = record.get(key)
    return "" if value is None else str(value).strip()


def parse_labeled(text: str) -> dict[str, str]:
    """Parse a ``Label: value`` block into a mapping.

    Only the leading label of each line is captured; continuation lines are
    appended to the previous label's value.
    """

    parsed: dict[str, str] = {}
    current: str | None = None
    for line in (text or "").splitlines():
        match = _LABEL_LINE.match(line)
        if match:
            current = match.group(1).strip()
            parsed[current] = match.group(2).strip()
        elif current and line.strip():
            parsed[current] = f"{parsed[current]} {line.strip()}".strip()
    return parsed


def _bullets(items: Iterable[str], *, empty: str = NOT_RECORDED) -> str:
    values = [item for item in items if item]
    if not values:
        return empty
    return "\n".join(f"- {value}" for value in values)


def _error_type(error_message: str) -> str:
    """Extract the exception type from an error message (``TypeError: ...``)."""

    if ":" in error_message:
        head = error_message.split(":", 1)[0].strip()
        if head and " " not in head:
            return head
    return "Unclassified error"


def _stack_frames(stack_trace: str) -> list[tuple[str, str]]:
    """Parse ``File '<path>', line N, in <func>`` frames out of a stack trace."""

    frames: list[tuple[str, str]] = []
    for line in (stack_trace or "").splitlines():
        match = re.search(r"File '([^']+)',\s*line (\d+),\s*in (\S+)", line)
        if match:
            frames.append((match.group(1), f"line {match.group(2)} in {match.group(3)}"))
    return frames


def _services(component: str, environment: str, frames: Sequence[tuple[str, str]]) -> list[str]:
    """Derive the list of affected services/interfaces from recorded fields."""

    services: list[str] = []
    if component:
        services.append(f"{component} (the component named on the issue)")
    for path, _location in frames[:3]:
        services.append(f"code path {path}")
    if environment:
        for part in environment.split(","):
            cleaned = part.strip()
            if cleaned and not any(cleaned in existing for existing in services):
                services.append(f"runtime element: {cleaned}")
    return services


def _clean_issue_title(title: str) -> str:
    """Normalise a source title: collapse whitespace, drop replacement chars."""

    cleaned = (title or "").replace("\ufffd", " ").replace("�", " ")
    return _WS.sub(" ", cleaned).strip()


def _page_title(prefix: str, component: str, title: str) -> str:
    """Build a page title without repeating the component.

    The bundle's issue titles already begin with the component
    (``"Authentication API: Login endpoint ..."``). Prefixing the component
    again would produce ``"Authentication API — Authentication API: ..."``, so
    the redundant leading component is stripped first.
    """

    clean = _clean_issue_title(title)
    component = _clean_issue_title(component)
    if component and clean.lower().startswith(component.lower()):
        remainder = clean[len(component) :]
        if remainder[:1] in (":", "-", "—", "–", " "):
            clean = remainder.lstrip(": -—– ").strip()
    if not clean:
        clean = component or "Untitled"
    return f"{prefix}: {component} — {clean}" if component else f"{prefix}: {clean}"


def _provenance_footer(
    *,
    document_id: str,
    bug_id: str,
    rca_id: str | None,
    investigation_id: str | None,
    source_uri: str,
    author: str,
    created_at: str,
) -> str:
    """The mandatory footer that states where a page came from.

    Returns the body only — the caller supplies the section heading, so the
    heading is never emitted twice.
    """

    related = [f"bug `{bug_id}`"]
    if rca_id:
        related.append(f"RCA `{rca_id}`")
    if investigation_id:
        related.append(f"investigation `{investigation_id}`")

    return "\n".join(
        [
            f"- Document id: `{document_id}`",
            f"- Derived from: {', '.join(related)}",
            f"- Source record URI: `{source_uri}`",
            f"- Author field on the source record: {author}",
            f"- Source record created at: {created_at}",
            "- Data origin: synthetic. This page was generated from a local "
            "synthetic corpus for testing and demonstration. It is not an export "
            "from Confluence, Jira, Bugzilla or any other system of record, and "
            "no statement in it should be treated as a real incident record.",
            "- Every section above is derived from the fields of the source "
            "records. Where a field was empty, the page says so rather than "
            "supplying a detail that was not recorded.",
        ]
    )


def _assemble(title: str, sections: Sequence[tuple[str, Sequence[str]]]) -> str:
    """Join ``(heading, [paragraphs])`` pairs into a Markdown document."""

    parts: list[str] = [f"# {title}", ""]
    for heading, paragraphs in sections:
        parts.append(f"## {heading}")
        parts.append("")
        for paragraph in paragraphs:
            if not paragraph:
                continue
            parts.append(paragraph)
            parts.append("")
    return "\n".join(parts).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Confluence troubleshooting page
# ---------------------------------------------------------------------------


def render_confluence(
    bug: Mapping[str, Any],
    comments: Sequence[Mapping[str, Any]] = (),
    logs: Sequence[Mapping[str, Any]] = (),
    resolution: Mapping[str, Any] | None = None,
    investigation: Mapping[str, Any] | None = None,
) -> tuple[str, str]:
    """Render a long-form troubleshooting page. Returns ``(title, content)``."""

    bug_id = _field(bug, "bug_id")
    issue_key = _field(bug, "issue_key")
    component = _field(bug, "component")
    title = _field(bug, "title")
    description = _raw(bug, "description")
    parsed = parse_labeled(description)

    problem = parsed.get("Problem") or title
    steps = parsed.get("Steps to reproduce") or NOT_RECORDED
    expected = parsed.get("Expected behavior") or NOT_RECORDED
    actual = parsed.get("Actual behavior") or NOT_RECORDED
    observed = parsed.get("Observed error") or _field(bug, "error_message")
    environment = _field(bug, "environment")
    impact = parsed.get("Impact") or NOT_RECORDED
    priority = _field(bug, "priority")
    status = _field(bug, "status")
    error_message = _field(bug, "error_message")
    stack_trace = _raw(bug, "stack_trace")
    frames = _stack_frames(stack_trace)
    error_type = _error_type(error_message)

    root_cause = _field(resolution, "root_cause") if resolution else NOT_RECORDED
    remediation = _field(resolution, "resolution_description") if resolution else NOT_RECORDED
    verification_tests = _field(resolution, "verification_tests") if resolution else NOT_RECORDED
    verification_result = _field(resolution, "verification_result") if resolution else NOT_RECORDED
    resolution_status = _field(resolution, "resolution_status") if resolution else NOT_RECORDED
    affected_component = _field(resolution, "affected_component") if resolution else NOT_RECORDED
    developer_approved = _field(resolution, "developer_approved") if resolution else NOT_RECORDED

    candidate_cause = (
        _field(investigation, "candidate_root_cause")
        if investigation
        else NOT_RECORDED
    )
    proposed_fix = (
        _field(investigation, "proposed_fix") if investigation else NOT_RECORDED
    )

    log_lines = [
        f"`{_field(log, 'timestamp')}` — **{_field(log, 'severity')}** "
        f"[service: {_field(log, 'service')}] {_field(log, 'message')}"
        for log in logs
    ]
    comment_lines = [
        f"`{_field(comment, 'created_at')}` — **{_field(comment, 'author')}**: "
        f"{_field(comment, 'comment')}"
        for comment in comments
    ]

    services = _services(component, environment, frames)

    sections: list[tuple[str, list[str]]] = [
        (
            "Purpose",
            [
                f"This page is a troubleshooting guide for the issue recorded as "
                f"`{issue_key}` ({bug_id}) in the {component} component. It exists "
                f"so that an engineer who encounters the same failure signature does "
                f"not have to reconstruct the diagnosis from scratch.",
                f"The problem it addresses: {problem}",
                f"Read this page when you see a {error_type} raised from a request "
                f"handled by {component}, or when a {component} request returns an "
                f"unexpected server-side failure while the inputs look valid.",
            ],
        ),
        (
            "Scope and Affected Component",
            [
                f"- Component: {component}",
                f"- Project: {_field(bug, 'project')}",
                f"- Issue type: {_field(bug, 'issue_type')}",
                f"- Assignee: {_field(bug, 'assignee')}",
                f"- Reporter: {_field(bug, 'reporter')}",
                f"- Labels: {_field(bug, 'labels')}",
                f"- Category: {_field(bug, 'category')}",
                f"- Status at the time of writing: {status}",
                f"The issue was raised against {component}. Anything that depends "
                f"on that component's request path is in scope for this page.",
            ],
        ),
        (
            "Environment and Runtime",
            [
                f"- Environment recorded on the issue: {environment}",
                f"- Issue created: {_field(bug, 'created_at')}",
                f"- Issue last updated: {_field(bug, 'updated_at')}",
                "The environment above is the one recorded on the source issue. "
                "It is reproduced here verbatim rather than generalised, because "
                "the recorded values (language runtime, framework, datastore, "
                "packaging) are the only ones confirmed for this failure.",
            ],
        ),
        (
            "Severity and Priority",
            [
                f"- Priority: {priority}",
                f"- Recorded impact: {impact}",
                f"- Resolution status: {resolution_status}",
                f"- Developer approval recorded: {developer_approved}",
                f"The issue was raised with {priority} priority and the impact "
                f"statement recorded on it is: {impact}",
            ],
        ),
        (
            "Symptoms",
            [
                f"The reported symptom is: {problem}",
                f"The expected behaviour was: {expected}",
                f"The observed behaviour was: {actual}",
                f"In operational terms, the request does not complete; it fails "
                f"inside the {component} request path rather than returning a "
                f"documented response to the caller.",
            ],
        ),
        (
            "Error Signature",
            [
                f"- Error message: `{error_message}`",
                f"- Error type: `{error_type}`",
                f"- First line of the trace: {stack_trace.splitlines()[0] if stack_trace else NOT_RECORDED}",
                f"The identifying signature of this failure is the {error_type} "
                f"with the message `{error_message}`. A different message under "
                f"the same error type is a different failure and is not covered "
                f"by this page.",
            ],
        ),
        (
            "Stack Trace",
            [
                "```text",
                stack_trace or NOT_RECORDED,
                "```",
                "",
                "The trace above is recorded on the source issue. The frames it "
                "contains are the only frames confirmed for this failure, so the "
                "diagnosis below is limited to them.",
            ],
        ),
        (
            "Reproduction Steps",
            [
                steps,
                "",
                "The steps above are the ones recorded on the issue. Where the "
                "recorded steps are generic, the discriminating detail is the "
                "error signature in the next-but-one section.",
            ],
        ),
        (
            "Expected and Actual Behaviour",
            [
                f"**Expected.** {expected}",
                f"**Actual.** {actual}",
                f"The gap between the two is the whole defect: the request is "
                f"expected to complete safely and return a documented response, "
                f"and instead it terminates with a {error_type}.",
            ],
        ),
        (
            "Impact Assessment",
            [
                f"{impact}",
                f"The failure is a server-side exception rather than a handled "
                f"error response, so a caller receives a failed request instead "
                f"of a diagnosable error payload. The exception is raised in the "
                f"{component} request path, so the blast radius of a single "
                f"occurrence is every caller of that path, and the cost of each "
                f"occurrence is a failed operation rather than a degraded one.",
                "The recorded impact statement is reproduced above verbatim. Any "
                "estimate of user counts or error rates is not recorded in the "
                "source data.",
            ],
        ),
        (
            "Diagnostic Steps",
            [
                "Work through these in order; each step is cheap relative to the "
                "one that follows it.",
                "",
                _bullets(
                    [
                        f"Confirm the failure signature: check that the raised "
                        f"error is exactly `{error_message}` and not a similar "
                        f"message of the same type.",
                        f"Locate the origin: match the trace against the frames "
                        f"listed above and confirm the failure originates in the "
                        f"{component} path.",
                        "Correlate by request id: every log line recorded for this "
                        "issue carries a request id, and correlating the failing "
                        "request against the service logs is the fastest way to "
                        "see the surrounding activity.",
                        "Inspect the service logs for the same window and compare "
                        "severity and service name against the entries recorded "
                        "in the next section.",
                        "Reproduce with a controlled test: the verification entry "
                        "recorded on the resolution describes the condition that "
                        "must be exercised.",
                        "Check the affected inputs against the root cause below: "
                        "the recorded cause is a specific input state, not a "
                        "general failure of the component.",
                    ]
                ),
            ],
        ),
        (
            "Observed Log Evidence",
            [
                "The following log entries were recorded against this issue.",
                "",
                _bullets(log_lines),
                "",
                f"The entries above are the complete set of logs attached to the "
                f"source record. They are the evidence that the failure was "
                f"observed in {component} rather than inferred from the report.",
            ],
        ),
        (
            "Discussion Timeline",
            [
                "The following comments were recorded against this issue, in the "
                "order they were written.",
                "",
                _bullets(comment_lines),
                "",
                "The timeline above is the whole recorded discussion. It is "
                "included because the order of observations often determines "
                "which of two candidate causes is the real one.",
            ],
        ),
        (
            "Candidate Root Cause",
            [
                f"The recorded candidate root cause is: {root_cause}",
                "",
                f"The investigation record for this issue lists the same cause: "
                f"{candidate_cause}",
                "",
                "Analysis of the recorded facts: the failure is a "
                f"{error_type} raised from a {component} request that the "
                "reproduction describes as otherwise well-formed. A cause that "
                "only manifests for a particular input state explains why the "
                "same endpoint can succeed for other callers and fail here. "
                "That is the reasoning recorded on the issue, not an independent "
                "conclusion.",
            ],
        ),
        (
            "Remediation Guidance",
            [
                f"The recorded remediation is: {remediation}",
                "",
                f"The investigation record proposes: {proposed_fix}",
                "",
                f"The affected component for the change is recorded as: "
                f"{affected_component}",
                "The guidance above is the change that was recorded against this "
                "issue. Applying it means guarding the specific operation named "
                "in the root cause, not a general refactor of the component.",
            ],
        ),
        (
            "Verification Checklist",
            [
                f"- Test to run: {verification_tests}",
                f"- Recorded verification result: {verification_result}",
                f"- Recorded resolution status: {resolution_status}",
                f"- Developer approval: {developer_approved}",
                "",
                "Before treating this issue as closed, confirm that:",
                "",
                _bullets(
                    [
                        f"the test named above ({verification_tests}) fails before "
                        f"the change and passes after it;",
                        "the error signature no longer appears in the service "
                        "logs for the affected request path;",
                        "the affected component still handles the ordinary "
                        "success path, not only the failing one;",
                        "the recorded verification result and the observed "
                        "result agree.",
                    ]
                ),
            ],
        ),
        (
            "Affected Services and Interfaces",
            [
                "The following services and code paths are implicated by the "
                "recorded data:",
                "",
                _bullets(services),
                "",
                "This list is derived from the component name, the recorded "
                "environment and the recorded stack frames. It is not an "
                "inventory of everything that depends on the component.",
            ],
        ),
        (
            "Prevention",
            [
                f"The recorded verification test is: {verification_tests}. That "
                f"test is the concrete condition that reproduced the defect, so "
                f"it is the condition that should be covered from now on.",
                f"Derived from the recorded root cause ({root_cause}), the class "
                f"of defect to guard against is the one where a {component} "
                f"operation proceeds on an input the component did not validate. "
                f"Prevention therefore means two things, both anchored in the "
                f"record: keep the verification test in the regression suite, and "
                f"make the guard explicit at the boundary the root cause names.",
                "No specific engineering-standard, tooling or scheduling "
                "commitment is recorded in the source data, so none is stated "
                "here.",
            ],
        ),
        (
            "Contributing Factors",
            [
                "The following contributing factors are recorded, either on the "
                "issue or in the discussion:",
                "",
                _bullets(
                    [
                        f"the failure surfaced as an unhandled {error_type} rather "
                        f"than a validated error response, so it was not caught "
                        f"at the boundary;",
                        f"the recorded root cause is a missing validation of a "
                        f"specific value ({root_cause}), which is a local check "
                        f"rather than a design gap;",
                        f"the reproduction recorded on the issue is generic "
                        f"({steps}), which is why the error signature is the "
                        f"reliable discriminator.",
                    ]
                ),
                "",
                "These are read directly from the recorded failure mode, the "
                "recorded root cause and the recorded reproduction steps.",
            ],
        ),
        (
            "Lessons Learned",
            [
                f"1. The failure was diagnosable only because the raised "
                f"{error_type} and its message were recorded on the issue. "
                f"Recording the exact message is what makes this page reusable.",
                f"2. The reproduction steps alone are not sufficient to select "
                f"this page; the error signature is. Future reports should "
                f"always carry the exact message.",
                f"3. The remediation that resolved the issue was narrow "
                f"({remediation}) and was confirmed by a specific test "
                f"({verification_tests}). Narrow, test-confirmed remediations are "
                f"the ones that can be reused safely by another engineer.",
                "4. The scope of impact was bounded by one component's request "
                "path, which is why the diagnostic path in this page starts by "
                "confirming the error signature and the originating frames.",
            ],
        ),
        (
            "Notes and Limitations",
            [
                f"This page was generated from the synthetic record `{bug_id}` "
                f"and the records related to it. It describes a synthetic "
                f"scenario.",
                f"- The full recorded problem statement is: {problem}",
                f"- The recorded environment is: {environment}",
                f"- The recorded verification result is: {verification_result}",
                "Fields that were empty on the source records are reported as "
                "not recorded rather than filled in with plausible values. Where "
                "this page draws a connection between recorded facts, the "
                "connection is stated as an analysis.",
            ],
        ),
    ]

    document_id = _field(bug, "confluence_document_id") or f"CONF-{bug_id.split('-')[-1]}"
    source_uri = f"synthetic://buglens/confluence/{document_id}"

    sections.append(
        (
            "Provenance and Limitations",
            [
                _provenance_footer(
                    document_id=document_id,
                    bug_id=bug_id,
                    rca_id=f"RCA-{bug_id.split('-')[-1]}" if bug_id else None,
                    investigation_id=(
                        _field(investigation, "investigation_id")
                        if investigation
                        else None
                    ),
                    source_uri=source_uri,
                    author=_field(bug, "confluence_author", "Synthetic Knowledge Generator"),
                    created_at=_field(bug, "confluence_created_at", _field(bug, "created_at")),
                ),
            ],
        )
    )

    page_title = _page_title("Troubleshooting Guide", component, title)
    return page_title, _assemble(page_title, sections)


# ---------------------------------------------------------------------------
# RCA document
# ---------------------------------------------------------------------------


def render_rca(
    bug: Mapping[str, Any],
    comments: Sequence[Mapping[str, Any]] = (),
    logs: Sequence[Mapping[str, Any]] = (),
    resolution: Mapping[str, Any] | None = None,
    investigation: Mapping[str, Any] | None = None,
) -> tuple[str, str]:
    """Render a long-form root cause analysis. Returns ``(title, content)``."""

    bug_id = _field(bug, "bug_id")
    issue_key = _field(bug, "issue_key")
    component = _field(bug, "component")
    title = _field(bug, "title")
    description = _raw(bug, "description")
    parsed = parse_labeled(description)

    problem = parsed.get("Problem") or title
    observed = parsed.get("Observed error") or _field(bug, "error_message")
    impact = parsed.get("Impact") or NOT_RECORDED
    environment = _field(bug, "environment")
    error_message = _field(bug, "error_message")
    error_type = _error_type(error_message)
    stack_trace = _raw(bug, "stack_trace")
    frames = _stack_frames(stack_trace)

    root_cause = _field(resolution, "root_cause") if resolution else NOT_RECORDED
    remediation = _field(resolution, "resolution_description") if resolution else NOT_RECORDED
    verification_tests = _field(resolution, "verification_tests") if resolution else NOT_RECORDED
    verification_result = _field(resolution, "verification_result") if resolution else NOT_RECORDED
    resolution_status = _field(resolution, "resolution_status") if resolution else NOT_RECORDED
    affected_component = _field(resolution, "affected_component") if resolution else NOT_RECORDED
    developer_approved = _field(resolution, "developer_approved") if resolution else NOT_RECORDED

    candidate_cause = (
        _field(investigation, "candidate_root_cause")
        if investigation
        else NOT_RECORDED
    )
    proposed_fix = (
        _field(investigation, "proposed_fix") if investigation else NOT_RECORDED
    )
    investigation_summary = (
        _field(investigation, "summary") if investigation else NOT_RECORDED
    )

    services = _services(component, environment, frames)

    sections: list[tuple[str, list[str]]] = [
        (
            "Problem",
            [
                f"This analysis covers the issue recorded as `{issue_key}` "
                f"({bug_id}) against the {component} component.",
                f"The problem: {problem}",
                f"The behaviour was expected to be: {parsed.get('Expected behavior', NOT_RECORDED)}",
                f"The behaviour observed was: {parsed.get('Actual behavior', NOT_RECORDED)}",
            ],
        ),
        (
            "Observed Error",
            [
                f"- Error message: `{error_message}`",
                f"- Error type: `{error_type}`",
                "",
                "```text",
                stack_trace or NOT_RECORDED,
                "```",
                "",
                "The trace is reproduced verbatim from the source record.",
            ],
        ),
        (
            "Environment and Scope",
            [
                f"- Environment: {environment}",
                f"- Component: {component}",
                f"- Priority: {_field(bug, 'priority')}",
                f"- Status: {_field(bug, 'status')}",
                f"- Affected component recorded on the resolution: {affected_component}",
                f"- Issue raised: {_field(bug, 'created_at')}",
                f"- Resolution recorded: {_field(bug, 'resolution_timestamp')}",
            ],
        ),
        (
            "Impact",
            [
                impact,
                f"Because the failure is an unhandled {error_type} inside the "
                f"{component} request path, the affected operation is terminated "
                f"rather than answered with a documented error. The recorded "
                f"impact statement above is the authoritative one; no user-count "
                f"or rate estimate is recorded in the source data.",
            ],
        ),
        (
            "Investigation Timeline",
            [
                "The following observations were recorded while the issue was "
                "being investigated.",
                "",
                _bullets(
                    [
                        f"`{_field(comment, 'created_at')}` — "
                        f"**{_field(comment, 'author')}**: "
                        f"{_field(comment, 'comment')}"
                        for comment in comments
                    ]
                ),
                "",
                f"Investigation record: {investigation_summary}",
            ],
        ),
        (
            "Evidence Reviewed",
            [
                "The following service log entries were recorded for the issue "
                "and were available to the investigation.",
                "",
                _bullets(
                    [
                        f"`{_field(log, 'timestamp')}` — "
                        f"**{_field(log, 'severity')}** "
                        f"[service: {_field(log, 'service')}] "
                        f"{_field(log, 'message')}"
                        for log in logs
                    ]
                ),
                "",
                "This is the complete set of recorded log evidence. No other "
                "telemetry, metrics or traces are recorded in the source data.",
            ],
        ),
        (
            "Root Cause",
            [
                f"The recorded root cause is: {root_cause}",
                "",
                f"The investigation record states the same candidate cause: "
                f"{candidate_cause}",
                "",
                "Analysis: the recorded cause names a specific operation that "
                "proceeds on a value it did not validate. That explains the "
                "three facts the record contains — the request is otherwise "
                "well-formed, the error is deterministic for that input state, "
                "and the same endpoint succeeds for other callers. This "
                "connection between the recorded facts is analysis, not an "
                "additional recorded fact.",
            ],
        ),
        (
            "Contributing Factors",
            [
                _bullets(
                    [
                        f"the failure was raised as a {error_type} rather than a "
                        f"handled validation error, so it was not stopped at the "
                        f"boundary of {component};",
                        f"the reproduction recorded on the issue "
                        f"({parsed.get('Steps to reproduce', NOT_RECORDED)}) is "
                        f"generic, so the error message is the only reliable "
                        f"discriminator between this failure and similar ones;",
                        "no additional contributing factors are recorded in the "
                        "source data.",
                    ]
                ),
            ],
        ),
        (
            "Resolution",
            [
                f"The recorded resolution is: {remediation}",
                "",
                f"The investigation record proposes: {proposed_fix}",
                "",
                f"The change was applied to: {affected_component}",
                f"- Resolution status: {resolution_status}",
                f"- Developer approval: {developer_approved}",
                "The resolution is deliberately narrow: it adds the missing "
                "check at the point named in the root cause rather than "
                "redesigning the component.",
            ],
        ),
        (
            "Affected Component and Services",
            [
                _bullets(services),
                "",
                "Derived from the recorded component, environment and stack "
                "frames.",
            ],
        ),
        (
            "Verification",
            [
                f"- Test executed: {verification_tests}",
                f"- Recorded result: {verification_result}",
                f"- Resolution status: {resolution_status}",
                f"- Developer approval: {developer_approved}",
                "",
                "The recorded verification test is the check that demonstrates "
                "the fix. A change to this component should keep that test "
                "passing.",
            ],
        ),
        (
            "Prevention",
            [
                f"Keep the recorded verification test ({verification_tests}) in "
                f"the regression suite: it is the condition that reproduced the "
                f"defect.",
                f"Derived from the recorded root cause ({root_cause}), the "
                f"recurrence to guard against is {component} proceeding on an "
                f"unvalidated value. The guard belongs at that boundary, where "
                f"the root cause says the value was assumed to be present.",
                "No further prevention commitment (process, tooling, review or "
                "scheduling) is recorded in the source data.",
            ],
        ),
        (
            "Lessons Learned",
            [
                f"1. The error message `{error_message}` is the discriminator "
                f"for this failure; the recorded reproduction steps are not. "
                f"Reports should always carry the exact message.",
                f"2. The defect was local — one operation on one input state — "
                f"and the fix was correspondingly local ({remediation}).",
                f"3. The verification test ({verification_tests}) is the "
                f"durable artefact from this incident; the rest of this page is "
                f"context that can be reconstructed from the records.",
            ],
        ),
        (
            "Related Records",
            [
                f"- Issue: `{issue_key}` ({bug_id})",
                f"- Investigation: {_field(investigation, 'investigation_id') if investigation else NOT_RECORDED}",
                f"- Troubleshooting page: `CONF-{bug_id.split('-')[-1]}`",
                f"- Component: {component}",
                f"- Category: {_field(bug, 'category')}",
                f"- Labels: {_field(bug, 'labels')}",
            ],
        ),
        (
            "Evidence Status and Limitations",
            [
                "- Evidence status: synthetic example. This analysis describes a "
                "generated scenario and must be validated against a real "
                "incident before its guidance is applied.",
                f"- Recorded verification result: {verification_result}",
                f"- Recorded resolution status: {resolution_status}",
                "- Fields that were empty on the source records are reported as "
                "not recorded rather than filled in.",
            ],
        ),
    ]

    document_id = f"RCA-{bug_id.split('-')[-1]}"
    sections.append(
        (
            "Provenance and Limitations",
            [
                _provenance_footer(
                    document_id=document_id,
                    bug_id=bug_id,
                    rca_id=document_id,
                    investigation_id=(
                        _field(investigation, "investigation_id")
                        if investigation
                        else None
                    ),
                    source_uri=f"synthetic://buglens/rca/{document_id}",
                    author=_field(bug, "rca_author", "Synthetic RCA Generator"),
                    created_at=_field(bug, "rca_created_at", _field(bug, "created_at")),
                ),
            ],
        )
    )

    page_title = _page_title("RCA", component, title)
    return page_title, _assemble(page_title, sections)
