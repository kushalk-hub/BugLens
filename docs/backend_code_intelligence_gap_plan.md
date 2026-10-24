# Backend & Code Intelligence — Gap Analysis & Implementation Plan

> **Canonical gap assessment** derived from [`docs/master.md`](master.md) §8.2 (defects), §8.3 (missing subsystems), §24 (Phase 2 P0/P1 scope), compared against the actual code in `backend/` and `code_intelligence/`.
>
> **Key finding:** `code_intelligence/` already has **most Phase 2 features implemented** (verification, patch_agent, pr, change_impact, graph persistence, sandbox) but `backend/` is **not wired to use them**. The investigation pipeline in `backend/app/services/investigation_service.py` never calls these new modules. Additionally, several fundamental items are missing from both.

---

## 1. What master.md expects (filtered per Phase 2 scope)

### Phase 2 P0 — must ship

| # | Item | master.md § |
|---|---|---|
| P0-1 | `sample_repo` with **two clean revisions** — buggy baseline + fixed revision | §24, §8.2 D3 |
| P0-2 | **Pinned revision end to end** — investigation, evidence rows, run records, report all name the SHA | §24, §8.2 D2 |
| P0-3 | **Per-test outcome capture** (JUnit XML) not just counts | §24 |
| P0-4 | **Test-integrity guard** — deleted/skipped/modified target test → `NEEDS_REVIEW` | §24, §8.2 D8 |
| P0-5 | **Deterministic verdict function** — `VERIFIED`, `NOT_VERIFIED`, `NEEDS_REVIEW`, `BLOCKED` all reachable | §24, §8.2 D1 |
| P0-6 | **Baseline vs candidate comparison** under same command and policy | §24 |
| P0-7 | **`PatchAgent` + delegated agent in sandbox** → candidate diff | §24, §8.3 |
| P0-8 | **Change-impact analysis** — direct and transitive impact from persisted `code_edges` | §24, §8.3 |
| P0-9 | **Persisted code graph** — `code_nodes` + `code_edges`, `graph_version` = SHA | §24, §8.2 D7 |
| P0-10 | **Draft PR** to target repository, with evidence, never merged | §24, §8.3 |
| P0-11 | **Review-queue write path** against `review_decisions` table | §24 |
| P0-12 | **Honest retrieval** — "store unavailable" ≠ "no match"; cross-corpus alignment | §24, §8.2 D4/D5 |
| P0-13 | **Dataset-agnostic evaluation harness** with reproducible baseline | §24 |
| P0-14 | **Reproducible clean-checkout path, CI, `ruff check .` green** | §24, §8.2 D10 |

### Phase 2 P1 — ship if safe

| # | Item | master.md § |
|---|---|---|
| P1-1 | **tree-sitter parsing** replacing Python `ast` | §24, §20.3.3 |
| P1-2 | **Personalised PageRank** ranking (if it beats current) | §24 |
| P1-3 | **Structural chunking** with sliding-window fallback | §24 |

### §8.2 Defects

| # | Defect | master.md § |
|---|---|---|
| D1 | `verification_status` is never set — always `NEEDS_REVIEW` | §8.2 |
| D2 | Nothing pinned to a revision — `commit_sha` is `""` | §8.2 |
| D3 | Fixture has no fixed revision — one commit, fix is uncommitted diff | §8.2 |
| D4 | Retrieval disabled by default (Postgres-only, sqlite .env) | §8.2 |
| D5 | Corpus and repository describe different applications | §8.2 |
| D6 | Test execution has no isolation; `docker/sandbox.Dockerfile` missing | §8.2 |
| D7 | Code graph never persisted to database | §8.2 |
| D8 | Test can be deleted/skipped/edited → suite still exits 0 | §8.2 |
| D9 | Citation contract not enforced — `facts`/`hypotheses` are free-form `list[str]` | §8.2 |
| D10 | `ruff check .` fails (102 errors); no CI; demo not reproducible | §8.2 |

---

## 2. What exists today

### 2.1 Backend (`backend/`)

| Capability | Status | Details |
|---|---|---|
| HTTP API — 10 operations | ✅ VERIFIED | health, POST/GET investigations, report, graphify (html/meta/report), metrics, search, search, webhooks | |
| Investigation pipeline (7 stages) | ✅ submit → retrieve → localize → plan → graph → tests → report | |
| Graphify HTML rendering | ✅ 114 KB HTML, 19 files / 118 symbols / 184 edges | |
| Deterministic localisation | ✅ 5 `CodeLocation`s, 3 files, line ranges + reasons | |
| LLM provenance / telemetry | ✅ `llm_calls` recorded | |
| Model-vs-deterministic labelling | ✅ `source=llm` vs `deterministic` | |
| Hybrid retrieval code | ✅ pgvector + ts_rank + pg_trgm → RRF | |
| Honest degradation | ✅ `embedding_backend`, `reranker`, `origin` distinguished | |
| **Verification function** | ❌ _Missing_ — never calls `code_intelligence.verification` | |
| **Commit SHA pinning** | ❌ _Missing_ — `SAMPLE_REPO_COMMIT_SHA` env var not read | |
| **PatchAgent integration** | ❌ _Missing_ — no endpoint/service to trigger patch generation | |
| **Draft PR integration** | ❌ _Missing_ — no endpoint/service for PR creation | |
| **Change-impact integration** | ❌ _Missing_ — no endpoint/service for impact analysis | |
| **Code graph DB persistence** | ❌ _Missing_ — graph is rendered to disk, not persisted to DB | |
| **Citation contract enforcement** | ❌ _Missing_ — free-form `list[str]` for facts/hypotheses | |
| **Per-test outcome details** | ❌ _Missing_ — report uses `TestRun.outcome` not per-test details | |

### 2.2 Code Intelligence (`code_intelligence/`)

| Capability | Status | Details |
|---|---|---|
| **Verification** (`verification/`) | ✅ BUILT | `verdict.py` (decide), `test_integrity.py` (4-flag guard), `compare.py`, `policy.py` |
| **Patch agent** (`patch_agent/`) | ✅ BUILT | `protocol.py`, `smolagents_adapter.py`, `openhands_adapter.py` |
| **Draft PR** (`pr/`) | ✅ BUILT | `draft_pr.py`, `review_decisions.py` |
| **Change impact** (`change_impact/`) | ✅ BUILT | `analyzer.py` (recursive CTE, depth-3), `models.py` |
| **Code graph persistence** (`graph/`) | ✅ BUILT | `persisted_graph.py` (upsert_nodes/edges, load), `graphify_to_db.py` (Graphify ingestion), `models.py`, `builder.py` |
| **Sandbox** (`sandbox/`) | ✅ BUILT | `policy.py` (hardened Docker flags), `runner.py` |
| **Test runner** (`test_runner/`) | ✅ BUILT | `runner.py`, `junit_parser.py`, `allowlist.py` |
| **Evidence extraction** (`evidence/`) | ✅ BUILT | `extract.py` |
| **Repository** (`repository/`) | ✅ BUILT | `repo.py` — verify_commit, file walking |
| **Symbols** (`symbols/`) | ✅ BUILT | `localize.py` (weighted term overlap), `model.py` |
| **Tests** (`tests/`) | ✅ 19 test files covering all modules | |
| **tree-sitter parsing** | ❌ _Missing_ — still uses Python `ast` | |
| **Personalised PageRank** | ❌ _Missing_ — uses weighted term overlap instead | |
| **Structural chunking** | ❌ _Missing_ — not implemented | |
| **coverage_map** | ❌ _Missing_ — no coverage capture at all | |

### 2.3 Key insight

**The code_intelligence/ modules are built but the backend doesn't call them.** The gap is primarily **integration wiring**, not **new implementation**.

---

## 3. Detailed implementation plan

### Phase 1: Fix the core defects (fix the 10 defects)

### Task 1: Fix D1 — Wire verification into the investigation pipeline (P0-4, P0-5)

#### What to do:

**Target:** `backend/app/services/investigation_service.py`

- [ ] **Wiring location:** At the end of investigation workflow (after stage 3/test run), after `repository.save_test_runs`:
  - Call `repository.save_plan ` to save_plan with investigation status changed -> also save `verification_status = VerificationStatus.NEEDS_REVIEW`
- [ ] **Verdict function integration** to call `from code_intelligence.verification.verdict import decide` with facts:
  - Test runs from baseline (before patch) and candidate (after patch) 
  - Test integrity results
  - The outcome objects -> 
  **>` Investigation` domain object in the repository_commands

**Target:** `backend/app/repositories/investigation_repository.py`

- [ ] `save_verification_status(investigation_id, status)` method
- [ ] `save_test_integrity` method

**Target:** `backend/app/api/v1/investigations.py`

- [ ] Endpoint to `POST /investigations/{id}/verify` to trigger verification with a candidate patch
- [ ] Or integrate into report endpoint

**Target:** `code_intelligence/verification/verdict.py`

- [ ] Verify `decide()` outputs `VERIFIED`, `NOT_VERIFIED`, `NEEDS_REVIEW`, `BLOCKED`
- [ ] Verify `compute_integrity()` catches deleted/skipped/modified tests

### Task 2: Fix D2 — Pin everything to a revision (P0-2)

**Target:** `backend/`

- [ ] Read `SAMPLE_REPO_COMMIT_SHA` from env (already defined in `core/config.py`? Check first)
- [ ] Pass `commit_sha` from request through the pipeline 
- [ ] Ensure every `TestRun` and `InvestigationRecord` has the actual commit SHA
- [ ] Add `verify_commit()` call before running tests

**Target:** `backend/app/services/investigation_service.py`

- [ ] At start of investigation: `repo_root = Path(SAMPLE_REPO_PATH)` → `repo.open repository` → `verify_commit(SHA)`→ get actual sha at runtime
- [ ] Pass `actual_sha` (not `request.commit_sha or ""`) through to `run_tests` and `repository`

### Task 3: Fix D3 — Create two clean revisions for sample_repo

- [ ] Commit the BL-001 fix as a new commit (e.g., `82d6feb..fix/bl-001-prefix`)
- [ ] Ensure both revisions are reachable in `git log` 
- [ ] Update sample_repo to have explicit buggy baseline and fixed commit 
- [ ] Write integration test `test_sample_repo_revisions.py` already exists in code_intelligence/tests/ — verify it passes

### Task 4: Fix D4 — Enable retrieval (Phase 2 P0-12)

- [ ] Ensure PostgreSQL is available and seeded
- [ ] Update `.env` default or provide docker compose path to Postgres
- [ ] Fix `retrieval/db.py` to gracefully fall back to SQLite for the demo path 
- [ ] Ensure `POST /api/v1/search` works end to end

### Task 5: Fix D5 — Cross-corpus alignment

- [ ] Align the seeded corpus in `database/seeds/seed_documents_full.json` with `sample_repo` 
- [ ] Or write migration that creates documents matching sample_repo files 
- [ ] The goal: historical matches can seed localisation 

### Task 6: Fix D6 — Docker sandbox (P0-7 sandbox)

- [ ] Create `docker/sandbox.Dockerfile`
- [ ] Wire `code_intelligence/sandbox/runner.py` into the test execution pipeline
- [ ] Ensure test runner uses sandbox isolation rather than `env=os.environ.copy()`

### Task 7: Fix D7 — Persist code graph to database (P0-9)

**Target:** `backend/app/services/investigation_service.py`

- [ ] After `_generate_graph()` finishes, call `code_intelligence.graph.graphify_to_db.ingest_graphify()` 
- [ ] Or call `code_intelligence.graph.persisted_graph.upsert_nodes()` with the built repo graph 
- [ ] Ensure `graph_version` is set to actual repo commit SHA

**Target:** `code_intelligence/graph/persisted_graph.py` or `graph_to_db.py`

- [ ] Verify `upsert_nodes()` and ` ON CONFLICT DO NOTHING` works with `UNIQUE(repo, kind, key)`
- [ ] Verify `load_edges()` can be called by change-impact analyzer

### Task 8: Fix D8 — Wire test-integrity guard in pipeline (P0-4)

**Target:** `backend/app/services/investigation_service.py`

- [ ] After test run `[ three stages find method `), Then: call `compute_integrity()` from the test_integrity file 
- [ ] Store integrity check results in repository 
- [ ] Condition the verdict (review_decision depends on the... )
- [ ] Include in decision summary

### Task 9: Fix D9 — Enforce citation contract

**Target:** `shared/api_contracts/models.py`

- [ ] Change `facts: list[str]` → `list[CitedFact]` with `evidence_id: EvidenceReference(file: line...]` 
- [ ] Add `EvidenceId = str` and
>`
- [ ] Change ` hypotheses/unknowns ` having: identifiers or free list items. Not include 
- [ ] Plans base model make PlanDetails to include CitedFact structures
- 
**Backend integration:**

- [ ] fact/hypothesis/ fales enforcement
- [ ] Evidence harness between retrieval and plan. The human is never the ones that authored

### Task 10: Fix D10 — Code quality, CI, reproducible build

- [ ] `ruff check .` fix all 100+ errors 
- [ ] Create `.github/workflows/ci.yml` 
- [ ] Ensure `.env.example`, clean checkout path

---

## Phase 2: Wire existing code_intelligence into backend

### Task 11: Wire PatchAgent (P0-7)

**Target:** `code_intelligence/patch_agent/`

- [ ] Already built: `protocol.py` (context pack, result, factory), `smolagents_adapter.py`, `openhands_adapter.py`
- [ ] No changes needed — just integration

**Target:** `backend/app/services/investigation_service.py`

- [ ] Add `propose` stage (stage 5) after existing report stage:
  - [ ] Build `ContextPack` from investigation data (title, description, code locations, test results, evidence)
  - [ ] Call `build_patch_agent().generate_patch(context_pack)`
  - [ ] Store generated diff in database
  - [ ] Return candidate diff in report response

**Target:** `backend/app/api/v1/investigations.py`

- [ ] Add `POST /investigations/{id}/propose` endpoint
- [ ] Or include in the investigation lifecycle

### Task 12: Wire Change-Impact Analysis (P0-8)

**Target:** `code_intelligence/change_impact/`

- [ ] Already built: `analyzer.py` (recursive CTE, depth-3 BFS), `models.py`
- [ ] Requires `code_edges` to be persisted (Task 7)

**Target:** `backend/app/services/investigation_service.py`

- [ ] After graph persistence, after _generate_graph and persist:
  Added changes: call `analyze_impact(changed_files, depth=3)`
  Store impact result in the database and return in report with double:
    - `direct vs transitive`

**Target:** `backend/app/api/v1/investigations.py`

- [ ] Add `impact` to the report response

### Task 13: Wire Draft PR creation (P0-10)

**Target:** `code_intelligence/pr/`

- [ ] Already built: `draft_pr.py` (build body, open via `gh` CLI), `review_decisions.py`

**Target:** `backend/app/services/`

- [ ] Create `pr_service.py` with:
  - [ ] `create_draft_pr(investigation_id, patch_diff, target_repo, ...)` 
  - [ ] Calls `code_intelligence.pr.draft_pr.open_draft_pr()`
  - [ ] Requires GitHub CLI to be configured

**Target:** `backend/app/api/v1/investigations.py`

- [ ] Add `POST /investigations/{id}/draft-pr` endpoint
- [ ] Gated on human approval

### Task 14: Wire Review-Queue write path (P0-11)

**Target:** `code_intelligence/pr/review_decisions.py`

- [ ] Already built: `record_review_decision()` persists to `review_decisions` table

**Target:** `backend/`

- [ ] Create `POST /investigations/{id}/review` endpoint
- [ ] Accept `accept` / `reject` with optional comment
- [ ] Call `record_review_decision()`
- [ ] On accept: gate the PR or Jira write

### Task 15: Wire Per-Test Outcome Capture (P0-3)

**Target:** `code_intelligence/test_runner/junit_parser.py`

- [ ] Already built — parses JUnit XML per-test results

**Target:** `backend/app/services/investigation_service.py`

- [ ] After `run_tests`, parse the JUnit report
- [ ] Store per-test outcomes in the database
- [ ] Include `test_outcome_details` in the report response

### Task 16: Wire Sandbox isolation into test runner (D6)

**Target:** `code_intelligence/test_runner/runner.py`

- [ ] Check if sandbox is available (Docker)
- [ ] If available: delegate to `sandbox/runner.py` 
- [ ] If not: keep working with isolation disclosure

**Target:** `code_intelligence/sandbox/`

- [ ] Already built: `policy.py` (hardened Docker flags), `runner.py` 
- [ ] Verify `docker/sandbox.Dockerfile` exists and is correct

---

## Phase 3: P1 features (ship if safe)

### Task 17: tree-sitter parsing (P1-1)

**Target:** `code_intelligence/parsing/`

- [ ] Create `tree_sitter.py`:
  - [ ] Use `tree-sitter` + `tree-sitter-language-pack` for multi-language parsing
  - [ ] Extract defs and refs via `tags.scm`-style queries
  - [ ] Handle `ERROR` nodes gracefully (fall back to line-window chunking)
- [ ] Wrap `ast_indexer.py` with a try/except that prefers tree-sitter, falls back to `ast`

### Task 18: Personalised PageRank ranking (P1-2)

**Target:** `code_intelligence/symbols/`

- [ ] Add `pagerank.py`:
  - [ ] Build file dependency graph from imports
  - [ ] Run personalised PageRank seeded by ticket-affected-file hints
  - [ ] Blend with semantic score from localisation

**Target:** `code_intelligence/graph/builder.py`

- [ ] Already builds file dependency graph edges — verify import edge extraction

### Task 19: Structural chunking with sliding-window fallback (P1-3)

**Target:** `code_intelligence/parsing/`

- [ ] Implement `chunking.py`:
  - [ ] Structural (cAST-style, 800–1200 tok per chunk) where tree-sitter parse succeeds
  - [ ] Sliding-window fallback on `ERROR` nodes

---

## Phase 4: Additional missing subsystems (deferred but tracked)

### Task 20: coverage_map (missing from both)

- [ ] Instrument test execution with `pytest-cov`
- [ ] Parse coverage XML/JSON
- [ ] Store in `coverage_map` table (schema defined in master.md §17)
- [ ] Needs post-hackathon

### Task 21: Missing-regression-test detection

- [ ] Requires coverage_map + git history (Task 20 must come first)
- [ ] Did the fix commit touch a test file? Does that test cover the changed lines?
- [ ] Output: `none` / `partial` / `covered`
- [ ] Needs post-hackathon

### Task 22: Duplicate detection, regression detection, triage, release-risk

- [ ] 7 of 8 historical-intelligence capabilities from §7.1
- [ ] Deferred to post-hackathon per §8.3

### Task 23: LangGraph orchestration

- [ ] Currently straight-line Python on FastAPI BackgroundTasks
- [ ] LangGraph with checkpointing deferred (§8.3, §20.3.5)

### Task 24: MCP read-only server

- [ ] Deferred (§8.3)

---

## 5. Priority ordering & dependencies

```
Phase 1 (must fix the defects before adding features):
  Task 1 (D1/verification) ───────────────────────── no deps
  Task 2 (D2/pin SHA) ─────────────────────────────── no deps
  Task 3 (D3/two revisions) ───────────────────────── no deps
  Task 4 (D4/enable retrieval) ────────────────────── needs Postgres
  Task 5 (D5/cross-corpus) ────────────────────────── after Task 4
  Task 6 (D6/sandbox Dockerfile) ──────────────────── no deps
  Task 7 (D7/persist code graph) ──────────────────── after Task 2 (SHA)
  Task 8 (D8/test integrity in pipeline) ──────────── after Task 1
  Task 9 (D9/citation contract) ───────────────────── no deps
  Task 10 (D10/CI + ruff) ─────────────────────────── after all fixes

Phase 2 (wire existing code_intelligence into backend):
  Task 11 (PatchAgent) ────────────────────────────── after Task 7 (graph), Task 2 (SHA)
  Task 12 (Change impact) ─────────────────────────── after Task 7 (persisted code_edges)
  Task 13 (Draft PR) ──────────────────────────────── after Task 11 (patch diff)
  Task 14 (Review queue) ──────────────────────────── after Task 8 (verdict), Task 11
  Task 15 (Per-test outcome) ──────────────────────── after Task 1, 8
  Task 16 (Sandbox isolation) ─────────────────────── after Task 6 (Dockerfile)

Phase 3 (P1 features):
  Task 17 (tree-sitter) ───────────────────────────── no deps
  Task 18 (PageRank) ──────────────────────────────── after Task 17? (optional)
  Task 19 (Structural chunking) ───────────────────── after Task 17

Phase 4 (deferred):
  Task 20 (coverage_map) ──────────────────────────── post-hackathon
  Task 21 (missing-test detection) ────────────────── after Task 20
  Task 22 (duplicate/triage/risk) ─────────────────── post-hackathon
  Task 23 (LangGraph) ─────────────────────────────── post-hackathon
  Task 24 (MCP server) ────────────────────────────── post-hackathon
```

---

## 6. Summary of what code_intelligence/ already provides that just needs backend wiring

| Module | Files | What backend must do |
|---|---|---|
| `code_intelligence/verification/` | `verdict.py`, `test_integrity.py`, `compare.py`, `policy.py` | Call `decide()` after test runs. Store verdict. |
| `code_intelligence/patch_agent/` | `protocol.py`, `smolagents_adapter.py`, `openhands_adapter.py` | Create `POST /investigations/{id}/propose` endpoint. Build ContextPack. |
| `code_intelligence/pr/` | `draft_pr.py`, `review_decisions.py` | Create `POST /investigations/{id}/draft-pr` and `.../review` endpoints. |
| `code_intelligence/change_impact/` | `analyzer.py`, `models.py` | Call `analyze_impact()` after patch. Return in report. |
| `code_intelligence/graph/` | `persisted_graph.py`, `graphify_to_db.py`, `builder.py`, `models.py` | Call `ingest_graphify()` or `upsert_nodes/edges()` after graph generation. |
| `code_intelligence/sandbox/` | `policy.py`, `runner.py` | Delegate test execution to sandbox runner when Docker available. |

---

## 7. Total work estimate

| Phase | Tasks | Estimated effort | Risk |
|---|---|---|---|
| Phase 1: Core defects | 10 tasks | High (2-3 weeks) | Medium — some require refactoring existing models |
| Phase 2: Wire modules | 6 tasks | Medium (1-2 weeks) | Low — code_intelligence modules are already tested |
| Phase 3: P1 features | 3 tasks | Medium (1-2 weeks) | Medium — tree-sitter new dependency |
| Phase 4: Deferred | 5 tasks | High (3-4 weeks) | High — depends on Docker, Postgres infra |