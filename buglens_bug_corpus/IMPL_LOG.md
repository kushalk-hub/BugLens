# Implementation Log — buglens_bug_corpus/

## Folder purpose
Bug corpus dataset for the BugLens benchmark (demonstration / Phase 2 expanded). Contains verified bug records, schema, reports, test scripts, and collection metadata derived from `pallets/flask`.

## Key files (all recovered from unreachable git objects + derived)
- `README.md` — original corpus overview (restored from unreachable blob)
- `data/bugs.jsonl` — 72 verified records (recovered from unreachable blob `60f177...`)
- `data/bugs_clean.jsonl` — derived clean set (preprocess output)
- `data/bugs.csv` — flat CSV export (derived)
- `data/confirmed_relationships.jsonl` — derived relationships
- `data/collection_checkpoint.json` — collection metadata
- `data/raw/` — sample source reference
- `schema/bug_record.schema.json` — JSON Schema definition
- `scripts/collect.py`, `preprocess.py`, `generate_summary.py`, `validate.py`
- `tests/test_collect.py`, `test_preprocess.py`, `test_validate.py`
- `reports/cleanup_report.md`, `final_delivery.md`, `phase2_proposal.md`, `source_selection.md`, `collection_report.md`, `validation_report.md`, `rejected_records.jsonl`

## Changes made in this folder
- Full dataset recovered from unreachable git objects (`git fsck`)
- Derived files (`bugs_clean.jsonl`, `bugs.csv`, `preprocess.py`) generated from recovered `bugs.jsonl`
- Original `README.md` restored; `IMPL_LOG.md` updated
- No structural changes to `backend/`, `ai/`, `retrieval/`, `shared/`
