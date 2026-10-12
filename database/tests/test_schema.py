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


def test_no_secret_columns():
    lowered = SCHEMA.lower()
    for banned in ("api_key", "api_token", "password", "secret"):
        assert banned not in lowered, f"schema must not contain secret column: {banned}"
