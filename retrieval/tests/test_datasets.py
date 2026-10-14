"""Tests for the dataset import / generation pipeline.

Pure-function coverage (no network, no database). File-based assertions skip
when the generated artifacts are absent so the suite stays green on a fresh
checkout before ``scripts/import_external.py`` has been run.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
import yaml

from retrieval.indexing.loader import _as_bool, _document_from_csv_row, _split_files
from scripts.generate_bugs import build_rows
from scripts.import_external import _extract_title

REPO_ROOT = Path(__file__).resolve().parents[2]
SEED_MINIMAL = REPO_ROOT / "database" / "seeds" / "seed_minimal.csv"
DUPLICATE_PAIRS = REPO_ROOT / "data" / "duplicate_pairs.yaml"


def test_split_files_uses_pipe_and_semicolon() -> None:
    assert _split_files("a.py|b.py") == ["a.py", "b.py"]
    assert _split_files("a.py;b.py") == ["a.py", "b.py"]
    assert _split_files("") == []
    assert _split_files(["a.py", "", "b.py"]) == ["a.py", "b.py"]


def test_as_bool_parses_common_values() -> None:
    assert _as_bool("true") is True
    assert _as_bool("false") is False
    assert _as_bool("1") is True
    assert _as_bool("0") is False
    assert _as_bool("", default=False) is False
    assert _as_bool(None, default=True) is True


def test_csv_row_maps_to_document() -> None:
    row = {
        "source_type": "JIRA",
        "external_id": "MOZ-1",
        "title": "A bug",
        "body": "Details",
        "source_url": "",
        "affected_files": "shop/pricing.py|shop/tax.py",
        "synthetic": "false",
    }
    doc = _document_from_csv_row(row)
    assert doc.source_type == "JIRA"
    assert doc.external_id == "MOZ-1"
    assert doc.source_url is None
    assert doc.synthetic is False
    assert doc.affected_files == ["shop/pricing.py", "shop/tax.py"]
    assert doc.content_hash


def test_extract_title_from_mozilla_description() -> None:
    description = (
        " Created by someone on Monday \n"
        "Additional Details  \n"
        "The nested table here is laid out wrong\n"
        "more text"
    )
    assert _extract_title(description) == "The nested table here is laid out wrong"


def test_generate_bugs_is_deterministic() -> None:
    first = build_rows(20, seed=7)
    second = build_rows(20, seed=7)
    third = build_rows(20, seed=8)
    assert first == second
    assert first != third
    assert len(first) == 20
    assert all(row["synthetic"] == "true" for row in first)
    assert all(row["affected_files"].startswith("shop/") for row in first)


@pytest.mark.skipif(not SEED_MINIMAL.exists(), reason="run scripts/import_external.py first")
def test_seed_minimal_has_expected_schema() -> None:
    with open(SEED_MINIMAL, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 50
    expected = {
        "source_type",
        "external_id",
        "title",
        "body",
        "source_url",
        "affected_files",
        "synthetic",
    }
    assert set(rows[0].keys()) == expected
    assert all(row["external_id"] for row in rows)


@pytest.mark.skipif(not DUPLICATE_PAIRS.exists(), reason="run scripts/import_external.py first")
def test_duplicate_pairs_are_valid() -> None:
    data = yaml.safe_load(DUPLICATE_PAIRS.read_text(encoding="utf-8"))
    pairs = data["pairs"]
    assert len(pairs) == 35
    for pair in pairs:
        assert pair["query"]
        assert pair["expected_external_id"]
        assert pair["label"] == "duplicate"


def test_csv_document_from_row_matches_normalize_shape() -> None:
    row = {
        "source_type": "RCA",
        "external_id": "T-1",
        "title": "t",
        "body": "b",
        "source_url": "confluence://x",
        "affected_files": "shop/pricing.py",
        "synthetic": "false",
    }
    doc = _document_from_csv_row(row)
    assert doc.source_url == "confluence://x"
    assert doc.affected_files == ["shop/pricing.py"]
    assert doc.content_hash
