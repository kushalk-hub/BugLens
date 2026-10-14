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

## Session 2 - 2026-10-14: Wiring closeout (plan Task 6; Tasks 4-5 by controller)
- Done this session: E2E proof only - created backend/tests/test_graphify_e2e.py
  (BL-001 file+function through HTTP POST /investigations + GET report; asserts
  top code_locations[0] is blueprints.py / register_blueprint). No production
  code added or changed (brief: fix wiring in Tasks 1-5 if RED, no scope expansion).
- Prior session-2 commits consumed (not mine): 4f13142 ai agent wrapper,
  2622bc7 driver-less env fixes (guarded psycopg imports, webhook test skip),
  2faf1d0 agent history/error normalization, e0fc20d localization seam +
  code_evidence persistence (Postgres + InMemory) + dynamic report limitations.
- Verification (all run this session, win32 / Python 3.11.7 / pytest 9.1.1):
  - pytest backend/tests/test_graphify_e2e.py -v -> 1 passed
  - Negative control (throwaway test, deleted after): same flow with
    SAMPLE_REPO_PATH unset -> IndexError on code_locations[0] (empty list),
    i.e. the exact pre-Task-5 RED signature; proves the E2E test is sensitive
    to wiring, not vacuous. SAMPLE_REPO_PATH set only via monkeypatch in tests.
  - pytest backend/tests ai/tests code_intelligence/tests -> 53 passed, 1 skipped
    (skip is the pre-existing driver-less webhook test)
  - ruff check backend/tests/test_graphify_e2e.py -> clean (exit 0);
    ruff format --check -> already formatted
- Known limits: Python-only indexing (*.py via ast; non-Python ignored; >500KB or
  malformed files skipped and counted); repo path resolved ONLY from
  SAMPLE_REPO_PATH env (unset/non-dir -> honest []); no LangGraph hard dep
  (ToolNode used when importable, identical heuristic fallback otherwise);
  Postgres code_evidence path untested here (no driver/DB in this env);
  pre-existing starlette formparsers PendingDeprecationWarning in test output
  (starlette 0.37.2 pin per controller ledger, out of scope); this file carries
  pre-existing non-UTF8 0x97 bytes from the Session 1 entry (left untouched).
