import pytest

from ai.workflows.investigation_graph import run_investigation
from shared.api_contracts import InvestigationPlan
from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    InvestigationCreateRequest,
)
from shared.enums.status import HypothesisStatus, StepStatus


def test_run_investigation_uses_supplied_evidence_and_ranks_hypotheses():
    bug = InvestigationCreateRequest(
        title="Payment total is incorrect with a coupon",
        description="Combining a discount and coupon returns the wrong total.",
        repro_steps="Apply a discount, then a coupon.",
    )
    history_matches = [
        HistoryMatch(
            record_id="history-coupon-1",
            title="Coupon and discount ordering",
            score=0.82,
            snippet="Applying the coupon before the discount affected the total.",
        ),
        HistoryMatch(
            record_id="history-upload-2",
            title="File upload timeout",
            score=0.99,
        ),
    ]
    code_locations = [
        CodeLocation(
            file_path="shop/pricing.py",
            symbol="calculate_total",
            start_line=24,
            end_line=41,
            reason="Candidate location supplied for investigation.",
        )
    ]

    plan = run_investigation(bug, history_matches, code_locations)

    assert plan.source == "heuristic"
    assert plan.facts[0] == f"User-reported issue: {bug.title}"
    assert plan.facts[2] == f"User-provided reproduction steps: {bug.repro_steps}"
    assert "history-coupon-1" in plan.facts[3]
    assert "shop/pricing.py (calculate_total), lines 24-41" in plan.facts[-1]
    assert len(plan.hypotheses) == 3
    assert "history-coupon-1" in plan.hypotheses[0].statement
    assert all(hypothesis.status is HypothesisStatus.PROPOSED for hypothesis in plan.hypotheses)
    assert plan.unknowns[0] == "The root cause has not been independently verified."


def test_run_investigation_handles_missing_evidence_without_inventing_findings():
    bug = InvestigationCreateRequest(
        title="Unexpected timeout",
        description="The request timed out.",
    )

    for plan in (run_investigation(bug), run_investigation(bug, [], [])):
        assert plan.facts == [
            "User-reported issue: Unexpected timeout",
            "User-reported details: The request timed out.",
        ]
        assert plan.hypotheses == []
        assert any("No history matches" in unknown for unknown in plan.unknowns)
        assert any("No code locations" in unknown for unknown in plan.unknowns)
        assert any("No test results" in unknown for unknown in plan.unknowns)


def test_run_investigation_returns_valid_plan_with_ordered_pending_steps():
    bug = InvestigationCreateRequest(
        title="Failure on startup",
        description="The application fails during startup.",
        stack_trace="Traceback (most recent call last): ...",
    )

    plan = run_investigation(bug)
    validated = InvestigationPlan.model_validate(plan.model_dump())

    step_names = [step.name for step in validated.steps]
    assert step_names == [
        "Clarify and reproduce the reported behavior",
        "Trace the supplied stack trace to identify the failing execution path",
        "Locate code associated with the reported behavior",
        "Search available history for similar reports",
        "Run relevant tests after identifying a candidate explanation",
    ]
    assert all(step.status is StepStatus.PENDING for step in validated.steps)
    assert validated.source == "heuristic"
    assert all(hypothesis.confidence is None for hypothesis in validated.hypotheses)


@pytest.mark.parametrize("stack_trace", [None, "Not provided", "  n/A  ", " NONE ", " \t "])
def test_placeholder_stack_trace_is_not_treated_as_evidence(stack_trace):
    bug = InvestigationCreateRequest(
        title="Unexpected timeout",
        description="The request timed out.",
        stack_trace=stack_trace,
    )

    plan = run_investigation(bug)

    assert not any("stack trace" in fact.lower() for fact in plan.facts)
    assert "Trace the execution path related to the reported behavior" == plan.steps[1].name


def test_real_stack_trace_is_included_as_user_supplied_fact():
    bug = InvestigationCreateRequest(
        title="Unexpected timeout",
        description="The request timed out.",
        stack_trace="Traceback (most recent call last):\n  File 'worker.py', line 12",
    )

    plan = run_investigation(bug)

    assert any("user supplied a stack trace" in fact.lower() for fact in plan.facts)
    assert "Trace the supplied stack trace to identify the failing execution path" == (
        plan.steps[1].name
    )
