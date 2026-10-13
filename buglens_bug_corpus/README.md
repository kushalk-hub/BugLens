# BugLens Flask Bug Corpus

A curated collection of real bug reports from the [pallets/flask](https://github.com/pallets/flask) repository, collected and validated for use in BugLens AI investigation research.

## Source

- **Repository:** [pallets/flask](https://github.com/pallets/flask)
- **License:** BSD 3-Clause "New" or "Revised" License
- **Default branch:** `main`
- **Collection date:** 2026-10-14

## Status

- Full dataset (`data/bugs.jsonl` — 71 verified records, ~473KB) was present at demo start but lost during repo cleanup (`git reset --hard`).
- This folder currently holds the `IMPL_LOG.md` and placeholder structure; `bugs.jsonl` must be restored from original source/backup before full benchmark use.
- `reports/`, `tests/`, `scripts/`, `schema/` directories are preserved by structure; contents should be re-added from dataset source.

## Restoration

To fully restore:
1. Copy `data/bugs.jsonl` and `collection_checkpoint.json` back into `data/`.
2. Restore `reports/`, `tests/`, `scripts/`, `schema/` content from dataset package.
