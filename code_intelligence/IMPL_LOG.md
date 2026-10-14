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

## Session 1 � 2026-10-14: Graphify foundation (plan Tasks 1-3)
- Graph models + builder: code_intelligence/graph/ (models.py, builder.py) � build_repo_graph streams *.py via ast, traversal-escape ValueError, >500KB/malformed counted as skipped.
- Symbol indexer + deterministic localize: parsing/ast_indexer.py, symbols/model.py, symbols/localize.py � weighted term overlap, threshold>=1 else [], history affected_files as hint-only boost.
- Three agent tools: graph/tools.py (build_graph_tool, query_symbols_tool, rank_candidates_tool) � LangGraph-free; localize extended with optional symbols param + file-overlap tie-break (backward compatible).
- Verification: pytest code_intelligence/tests -q 11/11 PASS; ruff clean on touched files (oracle_reference pre-existing errors untouched); localize top-1 sample_repo/src/tinyroute/blueprints.py register_blueprint for BL-001.
- Deferred minors (final review triage): MAX_SYMBOLS cap silent; nested symbols skipped; imports edges not deduped; coarse relative-import fallback; snippet slice end=None; lstrip prefix bug; repo_path=None indexes cwd; duplicate ranked init.
