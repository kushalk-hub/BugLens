# Implementation Log — sample_repo/

## Folder purpose
Sample / reference repository used by BugLens code-intelligence and retrieval modules for end-to-end testing (blueprints / routing bug reproduction). Contains `src/tinyroute/`, `tests/` (test_blueprints.py, test_config.py, test_context.py, test_errors.py), `reports/`, `inputs/`, and `DESIGN_PLAN.md`.

## Key files
- `DESIGN_PLAN.md` — benchmark design plan (BugLens 10–15 expansion)
- `src/tinyroute/` — reference application code (blueprint / routing logic)
- `tests/` — pytest suite reproducing known bugs
- `reports/` — evidence / output from test runs
- `pyproject.toml` / `README.md` — project metadata

## Changes made in this folder
- Added / updated test files and reports for demonstration (recent timestamps 10/14).
- Used by `code_intelligence/` (after `oracle_reference/` move) for verification scripts.
- Not a production module; safe to modify for benchmark purposes.
