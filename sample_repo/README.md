# tinyroute — BugLens Controlled Benchmark Fixture

## Purpose

This is a **controlled, synthetic benchmark fixture** for BugLens AI investigation.
It is NOT part of BugLens AI, NOT derived from Flask's source, and NOT a production framework.

It provides three investigation scenarios (BL-001, BL-002, BL-003) inspired by patterns
found in the historical `pallets/flask` bug corpus (`buglens_bug_corpus/`).

## How this relates to the corpus

The `inputs/history/historical_records.jsonl` and `inputs/source_manifest.json` document
the connection to real upstream records:
- **BL-001** is inspired by **FLASK-4935** (`pallets/flask` issue #4856, PR #4935): nested blueprint inheritance.
- The synthetic `tinyroute/blueprints.py` is independently implemented; the original Flask source (`src/flask/blueprints.py`) is NOT copied.

## Installation

```bash
# From sample_repo/
pip install -e .
```

No external services, no databases, no credentials required.

## Running tests

```bash
pytest tests/ -q
```

## Baseline revision

The `buggy-baseline` commit (recorded in `reports/baseline_commit.md`) contains:
- The intentional `BL-001` defect in `src/tinyroute/blueprints.py`
- The failing regression test in `tests/test_blueprints.py`
- The reference-fix verification script in `scripts/verify_fix.py`

## Reference fix

The reference fix is maintained OUTSIDE `sample_repo/` (see `oracle/` directory at repo root).
It is not available to the agent-facing benchmark.

## Evidence report

The evidence-report schema is at `reports/evidence_report.schema.json`.
A sample report validating BL-001 is at `reports/sample_evidence_report.json`.
