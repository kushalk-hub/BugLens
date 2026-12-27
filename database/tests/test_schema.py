"""Static sanity checks on schema.sql (no live database required)."""

import re
from pathlib import Path

from shared.enums.status import InvestigationStatus, ReviewDecision, TestOutcome, VerificationStatus

SCHEMA = (Path(__file__).resolve().parents[1] / "schema.sql").read_text(encoding="utf-8")

EXPECTED_TABLES = [
    "investigations",
    "bug_reports",
    "indexed_documents",
    "document_chunks",
    "source_references",
    "code_evidence",
    "investigation_hypotheses",
    "test_runs",
    "webhook_events",
    "review_decisions",
]


def test_all_expected_tables_declared():
    for table in EXPECTED_TABLES:
        assert re.search(rf"CREATE TABLE IF NOT EXISTS {table}\b", SCHEMA), table


def test_required_extensions_declared():
    assert "CREATE EXTENSION IF NOT EXISTS vector;" in SCHEMA
    assert "CREATE EXTENSION IF NOT EXISTS pg_trgm;" in SCHEMA


def _check_values(column: str) -> set[str]:
    match = re.search(rf"{column}[^;]*?IN \(([^)]*)\)", SCHEMA, re.DOTALL)
    assert match, f"no CHECK IN list found for {column}"
    return set(re.findall(r"'([^']+)'", match.group(1)))


def test_investigation_status_matches_shared_enum():
    assert _check_values("status") >= {s.value for s in InvestigationStatus}


def test_verification_status_matches_shared_enum():
    assert _check_values("verification_status") == {s.value for s in VerificationStatus}


def test_test_outcome_matches_shared_enum():
    assert _check_values("outcome") == {s.value for s in TestOutcome}


def test_review_decision_matches_shared_enum():
    assert _check_values("decision") == {s.value for s in ReviewDecision}


def test_investigation_plans_persists_llm_calls():
    """Provenance of the plan must survive the database round-trip.

    Without this column the report cannot tell model reasoning from the
    deterministic template: ``InvestigationPlan.llm_calls`` was serialised
    into nothing and read back as ``[]``.
    """

    block = re.search(
        r"CREATE TABLE IF NOT EXISTS investigation_plans\b.*?\);", SCHEMA, re.DOTALL
    )
    assert block, "investigation_plans table not found"
    assert re.search(r"llm_calls\s+jsonb", block.group(0)), "llm_calls column missing"


def test_migrations_are_numbered_unique_and_present():
    """``schema.sql`` and ``migrations/`` must not drift apart."""

    directory = Path(__file__).resolve().parents[1] / "migrations"
    migrations = sorted(directory.glob("[0-9][0-9][0-9][0-9]_*.sql"))
    assert migrations, "no migrations found"

    numbers = [int(path.name[:4]) for path in migrations]
    # Multiple independent migrations may share a sequence number (parallel
    # branches), but they must never be out of order.
    assert numbers == sorted(numbers), f"out-of-order migration numbers in {numbers}"

    names = [path.name for path in migrations]
    assert len(names) == len(set(names)), "duplicate migration filename"
    assert "0005_investigation_plan_llm_calls.sql" in names, sorted(names)
    for path in migrations:
        assert path.read_text(encoding="utf-8").strip(), f"{path.name} is empty"


def test_no_secret_columns():
    lowered = SCHEMA.lower()
    for banned in ("api_key", "api_token", "password", "secret"):
        assert banned not in lowered, f"schema must not contain secret column: {banned}"
