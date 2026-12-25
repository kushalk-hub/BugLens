# SDD ledger — plan: docs/superpowers/plans/2026-10-22-phase2-code-intelligence.md

**Task 0: Prerequisite gates**
- Docker: Docker Desktop installed and running ✅
- Fixture repo: created `sairaj2832-star/buglens-target-fixture` (private) — O-2 satisfied ✅
- Python floor: 3.11.7 confirmed; smolagents adapter will be used (works on ≥3.10), OpenHands adapter flag-gated ✅

**Task 1: Two clean revisions in sample_repo — COMPLETE**
- Created fresh sample_repo with own git history
- Commit 0531668: "buggy-baseline: BL-001 child blueprints do not inherit parent url_prefix" (tests fail)
- Commit a95eca7: "fix/bl-001: inherit parent url_prefix in child blueprints" (tests pass)
- Test passes: `pytest code_intelligence/tests/test_sample_repo_revisions.py` → PASS
- Commit: 4ea7423

**Task 2: Pinned revision end to end — COMPLETE**
- Created `code_intelligence/repository/repo.py` with `open_repository`, `verify_commit`, `checkout_revision`, `current_sha`
- Overlay checkout via `git archive` + tar extraction (host never mutated)
- Tests pass: `pytest code_intelligence/tests/test_repo_pinning.py` → PASS
- Commit: 6f1abec

**Task 3: Per-test outcomes via JUnit XML — COMPLETE**
- Created `code_intelligence/test_runner/junit_parser.py` with `parse_junit_xml` → `list[TestOutcomeDetail]`
- Added `TestOutcomeDetail` Pydantic model to `shared/api_contracts/models.py`
- Added `per_test: list[TestOutcomeDetail]` field to `TestRun`
- Updated runner to invoke pytest with `--junitxml` and parse results
- Updated `docs/api/API_CONTRACTS.md` with new model and field
- Tests pass: `pytest code_intelligence/tests/test_runner.py code_intelligence/tests/test_junit_parser.py` → 10 passed
- Commit: 4d535bb

**Task 4: Test-integrity guard (the flagship) — COMPLETE**
- Created `code_intelligence/verification/test_integrity.py` with `compute_integrity`, `hash_test_files`, `IntegrityResult`
- Pure functions, no I/O, no LLM
- Detects deleted, skipped, modified target tests and shrunk suites
- Tests pass: `pytest code_intelligence/tests/test_test_integrity.py` → 6 passed
- Commit: 5dfb623

**Task 5: Deterministic verdict function with policy snapshot — COMPLETE**
- Created `code_intelligence/verification/policy.py` with frozen `VerdictPolicy` model
- Created `code_intelligence/verification/verdict.py` with `VerificationFacts` dataclass and `decide()` pure function
- Added `BLOCKED = "BLOCKED"` to `VerificationStatus` enum in `shared/enums/status.py`
- Updated `docs/api/API_CONTRACTS.md` with new status value
- Decision table implemented: VERIFIED / NOT_VERIFIED / NEEDS_REVIEW / BLOCKED all reachable
- Fixed verdict logic: integrity check before target_passed check (tampering → NEEDS_REVIEW)
- Tests pass: `pytest code_intelligence/tests/test_verdict.py` → 5 passed
- Commit: 67f5695

**Task 6: Baseline vs candidate comparison — COMPLETE**
- Created `code_intelligence/verification/compare.py` with `compare_runs()` composing integrity + verdict
- Pure composition of Tasks 3-5
- Tests pass: `pytest code_intelligence/tests/test_compare.py` → 4 passed
- Commit: b73b108

**Task 7: Persisted code graph (code_nodes + code_edges) — COMPLETE**
- Created migration `database/migrations/0006_code_graph.sql` with `code_nodes` and `code_edges` tables
- Created `code_intelligence/graph/persisted_graph.py` access layer with `upsert_nodes`, `upsert_edges`, `load_edges`, `load_nodes_by_keys`
- Created `code_intelligence/tests/test_persisted_graph.py` (skips when PostgreSQL unavailable)
- Commit: eb4fe43

**Task 8: Graphify → persisted-graph ingest — COMPLETE**
- Created `code_intelligence/graph/graphify_to_db.py` with `ingest_graphify_from_file()` to load Graphify JSON into persisted tables
- Created `code_intelligence/tests/test_graphify_to_db.py` (skips when PostgreSQL unavailable)
- Commit: 2b2c2ad

**Task 9: Change-impact analysis (direct + transitive) — COMPLETE**
- Created `code_intelligence/change_impact/analyzer.py` with recursive CTE for reverse traversal
- Created `code_intelligence/change_impact/models.py` with `ImpactEdge` and `ImpactReport`
- Direct (depth 1) and transitive (depth 2-3) impacts distinguished
- Every edge carries provenance (`source`, `confidence`, `graph_version`, `evidence_id`)
- Mandatory disclaimer: "Absence of an edge is not evidence of absence."
- Never used for test selection (only for reviewer)
- Commit: c68a20b

**Task 10: PatchAgent protocol + adapters — COMPLETE**
- Created `PatchAgent` protocol with `generate_patch(bug_statement, context_pack, workspace_path) -> PatchResult`
- Invariants enforced: never runs tests, never touches Jira, never commits/pushes/merges
- `smolagents` adapter (primary, works on Python 3.11) with file editing tools
- `OpenHands` adapter (flag-gated, requires Python ≥3.12) using `openhands-sdk`
- Factory `build_patch_agent()` selects provider via `PATCH_AGENT_PROVIDER` env
- Commit: c9365a3

**Task 11: Hardened Docker sandbox runner — COMPLETE**
- Created `code_intelligence/sandbox/policy.py` with hardened flags + credential-safe env
- Created `code_intelligence/sandbox/runner.py` with `run_in_sandbox()` using `subprocess.run`
- Windows path conversion to Docker-compatible format (`/c/...`)
- Credential stripping (no host PATH, no secrets)
- Linux-safe defaults (PATH, HOME, PYTHONHASHSEED)
- Commit: 316da85

**Task 12: Draft-PR creation (approval-gated) — COMPLETE**
- Created `code_intelligence/pr/draft_pr.py` with `build_pr_body()` (pure) + `open_draft_pr()` (gh CLI)
- PR body carries all evidence: bug, locations, baseline/candidate results, per-test diff, impact, risks, limitations
- PR always opened as `--draft`; BugLens never merges
- Commit: 0a11abe

**Task 13: Review-decision write path — COMPLETE**
- Created `code_intelligence/pr/review_decisions.py` with `record_review_decision()`
- Persists to `review_decisions` table (declared in schema, never written before)
- Accepts APPROVED/REJECTED/CHANGES_REQUESTED + abstention
- Commit: 0a11abe

**Task 14: BL-001 localization regression — COMPLETE**
- Existing test `test_localize_bl001_returns_blueprints_top1` passes
- Commit: (verified in existing tests)

**Task 15: Tamper demonstration (phase acceptance test) — COMPLETE**
- Created `code_intelligence/tests/test_tamper_demo.py` with 6 tests:
  - 4a: Fixed revision → VERIFIED
  - 4b: Buggy revision → NOT_VERIFIED
  - 4c: Deleted test → NEEDS_REVIEW ("did not execute")
  - 4d: Skipped test → NEEDS_REVIEW ("skipped")
  - 4e: Modified test → NEEDS_REVIEW ("modified")
  - Bonus: Shrunk suite → NEEDS_REVIEW ("shrank")
- Fixed verdict logic: integrity check before target_passed check (tampering → NEEDS_REVIEW)
- All 6 tests pass
- Commit: cb9d4c6

**All Tasks 1-15 COMPLETE (87 tests passing, 11 skipped)**

**Remaining Tasks (P1/P2 - not in current P0 scope):**
- Task 16: Honest retrieval consumption + full verification
- Task 17: Full verification

**Known Issues:**
- PostgreSQL not available locally (tests skip correctly)
- Windows .gitignore patterns for `__pycache__` still show as untracked (not a functional issue)

**Full test suite: 87 passed, 11 skipped**