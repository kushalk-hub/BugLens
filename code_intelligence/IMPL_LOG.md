# Implementation Log — code_intelligence/

## Folder purpose
Code-intelligence module per BugLens architecture: repo analysis, parsing, localisation, test execution, and evidence collection. Must NOT access search/LLM internals or make verdict decisions.

## Existing subfolders (unchanged except log addition)
- `evidence/` — collected evidence artifacts
- `parsing/` — source parsing / AST extraction
- `repository/` — repo-level analysis helpers
- `symbols/` — symbol table / reference tracking
- `test_runner/` — test execution orchestration
- `tests/` — module unit tests
- `README.md` — module contract and task list

## New addition — `oracle_reference/` (moved from root)
- `blueprints_fixed.py` — reference fix for tinyroute blueprints module (child inherits parent prefix correctly; propagates combined prefix to routes)
- `verify_fix.py` — verification script that reproduces buggy baseline (`/items` vs `/shop/items`) and references the fixed module
- **Why moved:** Keeps reference fixes co-located with intelligence / verification logic instead of root-level clutter.

## Changes made in this folder
- Moved `oracle_reference/` into `code_intelligence/oracle_reference/`
- Added this `IMPL_LOG.md`
- No modifications to existing subfolders (`evidence`, `parsing`, `repository`, `symbols`, `test_runner`, `tests`)
