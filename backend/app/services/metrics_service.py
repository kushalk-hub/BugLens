"""Aggregated, honest metrics from the investigation repository.

Computed in Python from real records — nothing is extrapolated or cached.
A fresh database yields a zero-valued response, which the UI renders as an
honest empty state.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime

from backend.app.core.database import is_reachable
from backend.app.repositories.investigation_repository import (
    InvestigationRecord,
    InvestigationRepository,
)
from shared.api_contracts.models import MetricsResponse

_TERMINAL_STATUSES = {"COMPLETED", "BLOCKED", "FAILED", "NEEDS_REVIEW"}


def build_metrics(repository: InvestigationRepository) -> MetricsResponse:
    records = repository.list_records()
    by_status: Counter[str] = Counter(record.status for record in records)

    outcomes: Counter[str] = Counter()
    durations: list[int] = []
    for record in records:
        for run in repository.get_test_runs(record.id):
            outcomes[run.outcome.value] += 1
        if (
            record.status in _TERMINAL_STATUSES
            and record.created_at is not None
            and record.updated_at is not None
        ):
            durations.append(int((record.updated_at - record.created_at).total_seconds() * 1000))

    return MetricsResponse(
        total=len(records),
        by_status={key: value for key, value in sorted(by_status.items())},
        test_outcomes={key: value for key, value in sorted(outcomes.items())},
        avg_duration_ms=round(sum(durations) / len(durations)) if durations else None,
        generated_at=datetime.now(UTC),
    )
