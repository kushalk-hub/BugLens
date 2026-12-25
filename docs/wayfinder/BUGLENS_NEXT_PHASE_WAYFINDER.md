# BugLens — Next-Phase Wayfinder and Technical Execution Specification

| | |
|---|---|
| **Version** | 1.1 |
| **Status** | **Route charted. 9 of 12 Wayfinder tickets resolved; 3 open (2 on the frontier).** The delivery scope, runtime, isolation posture and patch-agent scope are **ratified**. The evaluation *strategy* is **ratified and dataset-agnostic**; the *corpus selection* is deferred to a dataset-assessment task and a selection decision. |
| **Last verified** | 2026-10-20 |
| **Verified against** | commit `69fcf661cdd6667e4cfefccd5446cbd481b2fefd`, branch `docs/production-readme-update` |
| **Wayfinder map** | [`docs/wayfinder/../../.scratch/buglens-next-phase/map.md`](../../.scratch/buglens-next-phase/map.md) |
| **Research corpus** | [`docs/wayfinder/research/`](research/) — four audited reports, every claim cited to `path:line` |
| **Environment used** | Windows 11, Python 3.11.7 (`.venv`), Node/Vite 5.4.21, PostgreSQL **not** running |
| **Delivery horizon** | ~24-hour implementation window for the next phase |

---

## 0. MASTER.md alignment (canonical)

`docs/MASTER.md` is canonical; where it disagrees with other docs, MASTER wins. The next-phase approach/targets are aligned to MASTER.md's 10 features and §20/§24:

- Approach: evidence before inference; deterministic before agent; reuse before rebuild; smallest thing that proves value; isolation operator-controlled; cite what you retrieved.
- Targets (P0 before 23 Oct 2026): two clean revisions + pinned SHA; per-test outcome (JUnit XML); test-integrity guard; deterministic verdict (VERIFIED/NOT_VERIFIED/NEEDS_REVIEW/BLOCKED) with policy snapshot; baseline vs candidate; PatchAgent + delegated agent in sandbox; change-impact analysis; persisted code graph (`graph_version`=SHA); draft PR; review-queue write path; honest retrieval; dataset-agnostic eval harness; reproducible clean checkout; `ruff check .` green.
- Runtime: console-only (no Docker). SQLite demo / PostgreSQL product. Heuristic planner default; OpenRouter optional.
- Graphify: conditional for change-impact only; PostgreSQL `code_nodes`/`code_edges` canonical.
- No auto-merge, no auto-close, no LLM as sole judge.

## 0. Member wayfinders (read first)

Per-member navigation docs for coding agents, with deadlines (hackathon 24 Oct 2026; all P0 work merged **before 23 Oct 2026**) and cross-member dependencies:

- Frontend: [`FRONTEND_WAYFINDER.md`](FRONTEND_WAYFINDER.md) — Member 1, `frontend/`
- Backend & AI: [`BACKEND_AI_WAYFINDER.md`](BACKEND_AI_WAYFINDER.md) — Member 2, `backend/` + `ai/`
- Retrieval & DB: [`RETRIEVAL_DATABASE_WAYFINDER.md`](RETRIEVAL_DATABASE_WAYFINDER.md) — Member 3, `retrieval/` + `database/`
- Code Intelligence: [`CODE_INTELLIGENCE_WAYFINDER.md`](CODE_INTELLIGENCE_WAYFINDER.md) — Member 4, `code_intelligence/` + `tests/`

Features to implement are sourced from `docs/MASTER.md` (10 features) and `docs/PHASE2_PM_DECISIONS.md` (P0/P1/P2).

## 1. Purpose, destination and how to read this document

**Purpose.** This is the navigation and handoff document for BugLens' next phase. It tells an
implementation agent what the system does today, what is missing, what to build next and why,
which technical approaches are already settled, what the input/output contracts are, how the work
must be verified, and where the remaining human decisions are.

**Destination.** *A single, comprehensive BugLens Next-Phase Wayfinder and Technical Execution
Specification that gives subsequent implementation agents an evidence-backed understanding of the
current codebase, the required end state, selected technical approaches, scope boundaries,
input/output contracts, work dependencies, verification requirements, and measurable acceptance
criteria.*

**How to read it.**

- Sections 3–4 are **verified fact**. Every status claim carries a `path:line`, a command with its
  observed output, or an explicit `UNVERIFIED` label.
- Sections 6, 8 and 10–17 are **the specification**. The scope boundary (section 6), the runtime
  (§8), the isolation posture (§14) and the patch-agent scope (§14) are **ratified human
  decisions** — they are binding. The input/output contracts, dependencies and acceptance criteria
  are the recommended and now-ratified direction.
- **Section 18 is dataset-agnostic by decision.** The evaluation *strategy*, the selection criteria
  and the gate definitions are ratified; the *corpus* is deliberately not chosen yet, because a real
  dataset is being obtained. §18 states the criteria the eventual corpus must satisfy.
- Section 18 contains **no invented thresholds**. Where a target number does not exist in the
  architecture or in measurement, it is labelled *proposed target*.
- Where this document contradicts `docs/MASTER.md` or `docs/TECHNICAL_ARCHITECTURE.md`, the
  contradiction is stated explicitly rather than silently resolved (section 4).

**What this document is not.** It is not a sprint plan, an hour-by-hour schedule, or an
implementation. It contains no feature code and no schema changes.

---

## 2. Executive summary

### 2.1 What BugLens is

An AI-assisted defect-investigation platform with two planes over one modular monolith:
**Plane A (Bug Intelligence)** retrieves historical defect evidence; **Plane B (Testing/Solving
Intelligence)** analyses the repository, localises the defect, executes the repository's own tests,
and reports. Its defining claim is that *an LLM's explanation is not proof* — facts are computed,
verdicts are deterministic, and abstention is a legitimate outcome.

### 2.2 Current state, in one paragraph

**The demo is real and it works.** A live submission on 2026-10-20 produced a genuine report: a
real `pytest` execution with captured stdout and exit code, a real Graphify page (19 files, 118
symbols, 184 edges), real model telemetry (`openrouter` / `cohere/north-mini-code:free` / 18.0 s),
and honest limitations. The frontend builds (`tsc -b && vite build`, 1658 modules) and its 69 tests
pass. The backend suite is **212 tests, 0 failures, 5 skipped, 21.9 s**. The honesty engineering
that `MASTER.md` asks for — stage-by-stage summaries, model-provenance labelling, "this retriever
did not run" limitations, deterministic verdict, explicit unknowns — is largely present and
credible.

**But the product is roughly a quarter of the way to its own specification, and the canonical
documents describe a system that does not exist.** The single largest finding is not a missing
feature — it is that **the demo's two halves describe different applications**. The retrieval
corpus is a synthetic "shop" domain (`shop/pricing.py`, 500 documents); the analysed repository is
"tinyroute". Zero overlap. So the product's central claim — *history informs the current-code
investigation* — cannot currently be demonstrated even once. Layered on top: the retrieval plane is
**entirely disabled** by the project's own default `.env`; `tree-sitter`, personalised PageRank,
structural chunking, coverage, missing-regression-test detection and the persisted code graph
**do not exist**; `LangGraph` is **not** the orchestrator; `verification_status` is hard-wired to
`NEEDS_REVIEW` and `VERIFIED`/`NOT_VERIFIED` are unreachable; nothing is pinned to a commit SHA;
and test execution runs with **no isolation whatsoever**.

### 2.3 The recommended delivery target — **RATIFIED 2026-10-20**

**P0 — "One bug, one pinned revision, one honest verdict, reproducible from a clean checkout."**
Not more features. Make the existing slice *true*: pin the revision, repair the corpus/repository
relationship, make the retrieval plane actually run and say so honestly, replace the
always-`NEEDS_REVIEW` verdict with a real deterministic policy, build a dataset-agnostic evaluation
harness with a reproducible baseline, and make a clean checkout reproduce the demo. See section 6.

**The measure of this phase is not the number of features. It is whether a reviewer who did not
build it can clone the repository, run one command, submit one bug, and receive a report whose
every claim is traceable and whose every "verified" is backed by a real test run against a named
commit.**

---

## 3. Repository reality audit

All findings below were verified on 2026-10-20 at commit `69fcf66`.

### 3.1 Inventory

| Item | Value | Evidence |
|---|---|---|
| Repository root | `D:\BugLens` | — |
| Branch | `docs/production-readme-update` | `git branch --show-current` |
| HEAD | `69fcf661cdd6667e4cfefccd5446cbd481b2fefd` | `git rev-parse HEAD` |
| Remote | `https://github.com/kushalk-hub/BugLens.git` | `git remote -v` |
| Recent commits | 20+ on the frontend/demo track; latest `69fcf66 feat(frontend): adopt Bauhaus design system…` | `git log --oneline -20` |
| Python | **3.11.7** (`.venv`) — `MASTER.md:502` flags OpenHands SDK as requiring ≥3.12 | `python --version` |
| Key deps installed | `fastapi 0.143.1`, `pydantic 2.14.1`, `langgraph 1.2.15`, `networkx 3.6.1`, `sentence-transformers 6.1.0`, `pgvector 0.5.1`, `psycopg 3.3.6`, `graphifyy 0.9.91`, `pytest 9.1.1`, `ruff 0.17.0` | `pip list` |
| **Absent** deps | `tree_sitter_language_pack`, `openhands_sdk`, `smolagents`, `pytest-cov`, `coverage`, `alembic` | `pip list`, `importlib.util.find_spec` |
| Modules | `backend/`, `ai/`, `retrieval/`, `code_intelligence/`, `shared/`, `database/`, `frontend/`, `tests/`, `scripts/`, `oracle_reference/`, `sample_repo/`, `buglens_bug_corpus/` | directory listing |
| Backend entry point | `backend.app.main:app` (`backend/app/main.py:83`) | — |
| Frontend | React **18.3.1** · Vite **5.4.21** · Tailwind **3.4.14** · TS 5.5.3 · Vitest 2.1.3 · `reactflow` present in `package-lock.json` but **not** in `package.json` | `frontend/package.json` |
| Database | `database/schema.sql` — **12 tables** + 5 migrations (`0001`–`0005`) | `database/` |
| CI | **None** — `D:\BugLens\.github` does not exist | `Test-Path .github` → `False` |
| Docs | 41 Markdown files under `docs/`, of which several are stale (section 4) | `glob docs/**/*.md` |

### 3.2 Verification actually executed

Every command below was run by this session. Outcomes are transcribed, not summarised.

| # | Command | Outcome |
|---|---|---|
| V1 | `python -m pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q --junit-xml=…` | **exit 0 — 212 tests, 0 failures, 0 errors, 5 skipped, 21.863 s** |
| V2 | same run with `-rs` | The 5 skips are all `retrieval/tests/test_search.py:41,56,62,67,74` — *"PostgreSQL not available: Retrieval requires PostgreSQL; the configured DATABASE_URL is not a PostgreSQL DSN."* |
| V3 | `python -m ruff check .` | **exit 1 — 102 errors.** `E501`×51, `I001`×19, `F401`×14, `E902`×6 (non-UTF-8 files under `buglens_bug_corpus/scripts/`), `E401`×2, `UP015`×2, `F841`×2, `B011`, `UP034`, `E731`, `B904`, `F821`, `B018`. 38 auto-fixable. **The demo plan's "ruff check clean" exit criterion (`docs/DEMO_REMAINING_WORK_PLAN.md:199`) is not currently met.** The only `F821` is in the untracked scratch script `move_hist.py:31` (not product code); the `F841`s are unused `app` locals in `sample_repo/tests/`; the `B011` is `assert False` in `sample_repo/tests/test_errors.py:13`. |
| V4 | `cd frontend && npm run build` | **PASS** — `tsc -b && vite build`; 1658 modules; `index-D-YSaQlM.js` 353.34 kB (gzip 104.45 kB); 30.59 s |
| V5 | `cd frontend && npx vitest run` | **PASS** — 16 test files, 69 tests, 24.54 s |
| V6 | `python -m uvicorn backend.app.main:app --port 8123` + `GET /health` | **200** `{"status":"down","version":"0.1.0","components":{"database":"down","llm":"unconfigured"},…}` |
| V7 | `POST /api/v1/investigations` (title *"Child blueprint does not inherit parent prefix"*) | **201** → `{"id":"b27ce8f5-1c38-4070-b156-1d093d3518f5","status":"PENDING","verification_status":null,"repo_url":null,"commit_sha":null,…}` |
| V8 | `POST` with an extra `repo_path` field | **400** `{"error":{"code":"VALIDATION_ERROR","message":"Request validation failed.","details":[{"field":"repo_path","issue":"Extra inputs are not permitted"}]}}` — the shared error envelope works, and `extra="forbid"` is real (`shared/api_contracts/models.py:32`) |
| V9 | `GET /api/v1/investigations/{id}` after 20 s | **status RUNNING**; 7 steps with live statuses and summaries: `submit:DONE`, `retrieve:DONE` ("No historical matches found."), `localize:DONE` ("5 code locations across 3 files"), `plan:DONE` ("source=llm · cohere/north-mini-code:free · 18.0s"), `graph:RUNNING`, `tests:PENDING`, `report:PENDING` |
| V10 | poll to completion | **status COMPLETED**, all 7 steps `DONE` |
| V11 | `GET /api/v1/investigations/{id}/report` | `verification_status=NEEDS_REVIEW`, `test_outcome=PASSED`, `commit_sha=null`, `policy_version="v1"`, `review_decision="PENDING"`, 7 facts, 3 hypotheses (all `PROPOSED`, `confidence=null`), 7 unknowns, **0** history matches, 5 code locations, 1 test run, 7 limitations, 1 `llm_calls` record |
| V12 | `GET /api/v1/investigations/{id}/graphify` | **200**, `text/html`, **114 385 bytes** — the real Graphify-Labs page |
| V13 | `GET /api/v1/investigations/{id}/graphify/meta` | `{"available":true,"origin":"graphify-labs","schema_version":"graphify-labs","files":19,"symbols":118,"edges":184,"invalid_files":0,"truncated":false,…}` |
| V14 | `GET /api/v1/metrics` | `{"total":1,"by_status":{"COMPLETED":1},"test_outcomes":{"PASSED":1},"avg_duration_ms":24157,…}` |
| V15 | `POST /api/v1/search` `{"query":"blueprint prefix"}` | `results: []`, `retrieval_methods: []`, `reranker: "disabled"`, `embedding_backend: "tfidf-fallback"`, `sources_searched: []`, one `failures` entry naming the PostgreSQL requirement — **and `ok` is not present on this response, but `retrieval.ok` in the report was `true` while `failures` was populated** |
| V16 | `GET /openapi.json` | **10 operations total** (9 under `/api/v1` + root `/health`, which is `include_in_schema=False`) |
| V17 | `git -C sample_repo log --oneline` | **one commit**: `82d6feb buggy-baseline: 12 seeded defects (BL-001 to BL-013)`; HEAD `82d6febe4081e70436bd38dc43208a2a35d647bc` |
| V18 | `git -C sample_repo status --short` | **`M src/tinyroute/app.py`, `M src/tinyroute/blueprints.py`** — the working tree already contains the BL-001 fix, uncommitted, on top of the "buggy baseline" commit |
| V19 | `SAMPLE_REPO_COMMIT_SHA` in `.env` | **empty** |
| V20 | `DATABASE_URL` / `INVESTIGATION_REPOSITORY` / `LLM_PROVIDER` in `.env` | `sqlite:///./buglens_demo.db` / `memory` / `openrouter` (key present, 73 chars) |
| V21 | corpus record count | `buglens_bug_corpus/data/bugs_clean.jsonl` = **72 records**, all `source_project=pallets/flask`, all `reproduction_status=patch_and_test_evidence_verified` |
| V22 | seed corpus size | `database/seeds/seed_documents_full.json` = **500 documents** (JIRA 93, RCA 95, CONFLUENCE 89, GITHUB_ISSUE 108, GITHUB_PR 115); `seed_documents.json` = 6; `seed_minimal.csv` = 1803 lines |
| V23 | corpus ↔ repository domain overlap | **0** occurrences of `tinyroute` in the seed corpus; **140** occurrences of `shop/pricing` |
| V24 | untracked footprint | `.buglens/` = **1 668 directories / 16.2 MB** of Graphify output; 31 root PNGs; `artifacts/`; `.playwright-mcp/`; `frontend/test-results/`, `frontend/vitest-output.txt`, `frontend/playwright_output.txt` — **none are git-ignored** |

### 3.3 Capability status, with evidence

Status vocabulary per the brief: **Implemented and verified** · **Implemented but unverified** ·
**Partially implemented** · **Failing** · **Missing** · **Blocked** · **Planned** · **Proposed
decision** · **Open decision** · **Deferred / out of scope**.

#### Bug intake and orchestration

| Capability | Status | Evidence |
|---|---|---|
| Bug intake API with validation | **Implemented and verified** | V7/V8; `shared/api_contracts/models.py:60-89`; `extra="forbid"` enforced; `repo_path` rejected |
| Shared error envelope (400, not 422) | **Implemented and verified** | V8; `backend/app/main.py:62-69` |
| Background execution | **Implemented and verified** | V9–V10; `backend/app/api/v1/investigations.py:32` (FastAPI `BackgroundTasks`) |
| Seven-stage pipeline with per-stage status + summary | **Implemented and verified** | V9; `backend/app/services/investigation_service.py:102-234` |
| Watchdog for stuck investigations | **Implemented but unverified** | `investigation_service.py:322` (300 s); no test covers it; **its deadline is shorter than the Graphify CLI's own budget (300+180 s, `code_intelligence/graph/graphify_adapter.py:38-39`)**, so a healthy-but-slow graph run can be marked `FAILED` |
| **LangGraph orchestration** | **Missing (as specified)** | The only `StateGraph` is a 3-node localization graph (`ai/workflows/localization_agent.py:94`) with no conditional edges, no checkpointer, no recursion limit, called only by its own test. The production pipeline is the straight-line function `investigation_service.py:290-403`. `langgraph` is an optional extra and is **not installed** in `docker/backend.Dockerfile` |
| `recursion_limit ≈ 25`, super-step checkpoints, idempotent writes | **Missing** | No checkpointing code exists |
| `docs/decisions/DEC-015-langgraph.md` | **Missing** | Cited at `docs/MASTER.md:1137`; file does not exist |

#### Retrieval / historical bug intelligence

| Capability | Status | Evidence |
|---|---|---|
| PostgreSQL + pgvector + tsvector + pg_trgm schema | **Implemented and verified** | `database/schema.sql:8,9,97,98,103,104` |
| Genuine hybrid search (cosine ⊕ `ts_rank` ⊕ `pg_trgm` → weighted RRF, k=60, top_k=10, candidate_limit=50, weights 1.0) | **Implemented but unverified** | `retrieval/hybrid_search/{semantic,keyword,fuzzy,rrf,search}.py`; `retrieval/config.py:46-54`. **Unverified in this environment because PostgreSQL was not running** — the 5 skipped tests are exactly the DB-backed ones |
| RRF weight misalignment when a stage fails | **Failing (defect)** | `retrieval/hybrid_search/search.py:341-352` pairs positionally; `:265-287` appends no ranking on exception |
| Cross-encoder reranking | **Implemented but unverified** — disabled by default, no test | `retrieval/config.py:60`; unavailable → labelled `lexical_fallback` (never silently mislabelled) |
| Local embeddings (`all-MiniLM-L6-v2`, dim 384) | **Implemented but unverified** — ~90 MB runtime download, not in the local HF cache | `retrieval/embeddings/`; TF-IDF fallback at `semantic.py:55-57` |
| Retrieval diagnostics (`RetrievalDiagnostics`) | **Implemented and verified** | `shared/api_contracts/models.py:255-271`; visible in V11/V15 |
| `RetrievalDiagnostics.ok` semantics | **Failing (defect)** | V11: `ok: true` alongside a non-empty `failures` list. A search that never ran is presented as a successful search with zero results. `SearchResponse` has no `ok` field at all — the two response shapes disagree |
| Honest "found nothing" vs "search failed" | **Implemented and verified** | `retrieval/hybrid_search/search.py:367-373` → `[]`; `backend/app/services/investigation_service.py:86-95` distinguishes the two |
| Duplicate detection | **Missing** | zero hits for a duplicate-detection implementation outside a hard-coded seed |
| Regression detection (fixed → reopened) | **Missing** | — |
| Historical-fix retrieval from real commit diffs | **Missing** | `retrieval/integrations/github/client.py` fetches commit *messages* only |
| Log-signature matching | **Missing** | — |
| Triage suggestion with abstain path | **Missing** | zero hits for `abstain` / `triage` in `*.py` |
| Release-risk scorecard | **Missing** | zero hits for `scorecard` |
| Citation verification | **Missing** | zero hits for `citation`; `backend/app/services/evidence_service.py` performs no validation |
| Context-pack artefact (versioned, cited) | **Missing** | no context-pack entity exists; `MASTER.md:103` and `TECHNICAL_ARCHITECTURE.md:2.1` both describe one |
| Jira client | **Implemented but unverified — entirely unwired** | `retrieval/integrations/jira/client.py`; `fetch_issues` is called by nothing |
| GitHub client | **Implemented but unverified — entirely unwired** | `retrieval/integrations/github/client.py`; `fetch_commits` called by nothing |
| Confluence client | **Implemented and verified** | `scripts/sync_confluence.py`; `retrieval/tests/test_confluence.py` |
| Webhook verification (HMAC) | **Implemented and verified** | `retrieval/webhooks/verify.py`; `retrieval/tests/test_webhooks.py`; `backend/tests/test_webhook_api.py` |
| Webhook *processing* | **Missing** | `webhook_events.processed` is never set |

#### Code intelligence / testing

| Capability | Status | Evidence |
|---|---|---|
| Repository graph builder (files, classes, functions) | **Implemented and verified** | `code_intelligence/graph/builder.py:73`; `code_intelligence/parsing/ast_indexer.py:11`; exercised by `code_intelligence/tests/test_graph_builder.py` |
| **`tree-sitter` parsing** | **Missing** | `pyproject.toml:11-45` does not list it; the indexer uses the Python `ast` module. `MASTER.md:700` and `TECHNICAL_ARCHITECTURE.md:176` call tree-sitter FINAL. Individual `tree-sitter-*` wheels are installed but unreferenced |
| Byte offsets, `test` node kind | **Missing** | `code_intelligence/graph/models.py:9-15` — `kind` is `Literal["file","class","function"]`, lines only |
| Parse-error fallback | **Missing** | `builder.py:116-120` skips and counts errors; there is no sliding-window / line-window fallback |
| Personalised PageRank | **Missing** | zero `networkx` usage in the codebase; `MASTER.md:700`/`:869` call it FINAL |
| Structural chunking | **Missing** | `retrieval/indexing/chunker.py:20` is a Markdown *section* splitter for documents, not a code chunker |
| Persisted code graph (`code_nodes`, `code_edges`, `graph_version`) | **Missing** | not in `database/schema.sql` (12 tables, none of them these) |
| Pinned repository revision | **Missing** | V17–V19; `SAMPLE_REPO_COMMIT_SHA` is read by **zero** Python code; `code_evidence.commit_sha` hard-coded `""` (`backend/app/repositories/investigation_repository.py:428`); `TestRun.commit_sha` is a required `str` populated with `""` (`shared/api_contracts/models.py:209`) |
| Working tree ≠ pinned commit | **Failing (defect)** | V18 — `M src/tinyroute/app.py`, `M src/tinyroute/blueprints.py`. The BL-001 fix is applied uncommitted, so the live test run's `PASSED` describes a tree that is not the recorded revision |
| Deterministic localisation (file + symbol + line range + reason) | **Implemented and verified** | V11 — 5 locations across 3 files, real line ranges; `code_intelligence/symbols/localize.py:192-195` |
| `confidence` / `evidence_id` on a location | **Missing** | `shared/api_contracts/models.py:172-177` — `CodeLocation` has neither field |
| Real test execution with captured output | **Implemented and verified** | V11 — `pytest tests/test_blueprints.py -q`, exit 0, 2 passed, stdout captured, 2264 ms, real timestamps |
| Runner hard-wired to one file | **Partially implemented** | `code_intelligence/test_runner/runner.py:49` requires `tests/test_blueprints.py`; the pipeline runs only that (`backend/app/services/investigation_service.py:370`) |
| Exit-code → outcome classification | **Partially implemented (defect)** | `runner.py:42-46,65-72` — exit 0 → `PASSED`, *everything else* → `FAILED`. A missing dependency or a collection error is reported as a **test failure**. Only allow-list rejection and timeout yield `INCONCLUSIVE`. The planned exit-2/exit-5 → `INCONCLUSIVE` rule was never implemented |
| `BLOCKED` / `NEEDS_REVIEW` as `InvestigationStatus` | **Missing** | `shared/enums/status.py:19-25` declares them; `investigation_service.py` never sets either |
| **Test-execution isolation** | **Missing (security)** | `code_intelligence/test_runner/runner.py:54-61` — `subprocess.run([sys.executable,"-m",*tokens], shell=False, cwd=repo, timeout=≤60s, env=os.environ.copy())`. The analysed repository's code executes as the service user (root in the backend container), with the backend's full secret environment and unrestricted network. `docker/sandbox.Dockerfile` is marked *planned* and **absent**; `docker-compose.yml:16-17` nonetheless describes an isolated sandbox. Directly contradicts `MASTER.md:807` and `MASTER.md:198-213` |
| Coverage measurement | **Missing** | not a dependency, no code path, no `coverage_map` table, no `.coverage` artefact. `MASTER.md:791` calls missing-test detection the flagship capability and `:882` calls coverage "the first Plane-B build item" |
| Missing-regression-test detection (`none`/`partial`/`covered`) | **Missing** | — |
| Coverage-guided test generation | **Missing** | — |
| Baseline vs candidate (fail-before / pass-after) comparison | **Missing** | — |
| Graphify integration (real CLI, offline, deterministic) | **Implemented and verified** | V12/V13 — 114 385-byte page; `origin: graphify-labs`; 19 files / 118 symbols / 184 edges; `code_intelligence/graph/graphify_adapter.py:104-128` |
| Graphify edges loaded into the database | **Missing** | `load_graphify_json` has no consumer; `code_nodes`/`code_edges` do not exist |
| Graphify's two named gaps (test-to-code edges, git SHA recording) | **Missing** | `MASTER.md:727-729`; neither filled |
| Blast-radius / change-impact traversal | **Missing** | `TECHNICAL_ARCHITECTURE.md:4.5` gives the recursive SQL; no such query or function exists |
| `evidence/extract.py` | **Implemented but unverified — dead code** | called only by `code_intelligence/tests/test_evidence.py`; the pipeline persists `code_evidence`/`test_runs` directly |

#### Evidence, verdict and reporting

| Capability | Status | Evidence |
|---|---|---|
| Deterministic `test_outcome` from exit code | **Implemented and verified** | V11 — `PASSED`; `runner.py:65` → `investigation_service.py:754-757` |
| **Real verification status** | **Failing (defect)** | `verification_status` is written `None` once at creation (`investigation_service.py:196`) and never again; the report returns `record.verification_status or NEEDS_REVIEW` (`:758`). **`VERIFIED` and `NOT_VERIFIED` are unreachable; there is no verification function at all.** V11 confirms `NEEDS_REVIEW` on a fully successful run |
| Facts / hypotheses / unknowns separation | **Implemented and verified** | V11 — 7 / 3 / 7, correctly separated, all hypotheses `PROPOSED` with `confidence=null` |
| "The model never authors an identifier" | **Missing (not enforced)** | `backend/app/services/evidence_service.py` performs no validation; `facts`/`hypotheses`/`unknowns` are free-form `list[str]` (`shared/api_contracts/models.py:199-204`), so a model can state a non-existent `file:line` and it is persisted and displayed as a fact |
| Model may set hypothesis status | **Partially implemented (leak)** | `ai/llm/client.py:128-130` lets the model set `hypotheses[].status` (enum-validated but not grounded). V11 shows `PROPOSED` in practice |
| Model provenance (`llm_calls`) | **Implemented and verified** | V11 — provider, model, latency_ms, prompt_tokens 568, completion_tokens 1418, `succeeded: true`; persisted by migration `0005_investigation_plan_llm_calls.sql` |
| Reasoning-source labelling (`source=llm` vs `deterministic template`) | **Implemented and verified** | V9 step summary: `"source=llm · cohere/north-mini-code:free · 18.0s"`; `investigation_service.py:266-272` |
| Limitations list | **Implemented and verified** | V11 — 7 limitations including per-retriever "did not run or failed" and the Postgres reason |
| **Facts vs. actual results reconciliation** | **Partially implemented (defect)** | V11 — the model's `unknowns` still say *"Current test output or failure reason."* after the test had already run and passed. `unknowns` are frozen at plan time and never reconciled against the deterministic results |
| Versioned policy snapshot | **Missing** | `policy_version` is the hard-coded string `"v1"` (`shared/api_contracts/models.py:321`); thresholds are config values with no snapshot |
| Review queue / `review_decisions` | **Missing** | table declared in `schema.sql`; no application code touches it; `review_decision` in the report is always `PENDING` |
| `investigation_hypotheses` table | **Missing (unused)** | declared in `schema.sql`; hypotheses actually live in `investigation_plans.hypotheses` jsonb |
| MCP server | **Missing** | `MASTER.md:219`, `TECHNICAL_ARCHITECTURE.md:56` |
| Evaluation workspace | **Partially implemented (defect)** | `scripts/evaluate_retrieval.py` exists but computes `mean Prec@k = len(results)/k` (`:68`) — not precision. No F1, no per-config comparison, no false-positive rate, no latency, no citation or localisation metric. The corpus it targets (`data/processed/`, `data/raw/`, `archive (10)/`) is **absent**; 0 of 35 targets in `data/duplicate_pairs.yaml` exist in the committed seeds, so the recorded `Recall@10 = 1.000` (`data/README.md:64-68`) is **not reproducible** |
| Labelled corpus available but unused | **Present, unimported** | V21 — 72 Flask records with fix SHAs, changed files, changed symbols, regression-test files, real `test_command` strings. No importer exists |
| Duplicate-pair benchmark validity | **Failing** | `data/duplicate_pairs.yaml`: 35 pairs, all `label: duplicate`, query built from the target's own `title + body[:280]` (`scripts/import_external.py:177`) — **self-retrieval with no negatives**, so it cannot measure discrimination |

#### Frontend and delivery

| Capability | Status | Evidence |
|---|---|---|
| Production build | **Implemented and verified** | V4 |
| Unit tests | **Implemented and verified** | V5 — 16 files / 69 tests |
| E2E evidence | **Missing** | Playwright is not installed and not a dependency; `frontend/playwright_output.txt` is a **Vitest failure log** ("Vitest failed to access its internal state" ×13 → "No tests found"); `frontend/test-results/.last-run.json` = `{"status":"failed","failedTests":[]}` |
| Recorded vitest output validity | **Failing** | `frontend/vitest-output.txt` (56/56, 15 files) is from a different tree state — it lists `light-canvas.test.tsx` (absent now) and omits `MetricsPage.test.tsx` and `reportAggregation.test.ts` (both present) |
| Real data: investigation, report, metrics, graphify | **Implemented and verified** | `frontend/src/services/`, V11–V14 |
| Browser-local data: `/repositories` | **Implemented** — `localStorage` only; seeds one synthetic "BugLens demo corpus (demo)" card | `frontend/src/services/repoStore.ts:32-46` |
| Browser-local data: `/investigations` and `/reports` lists | **Implemented** — the list *membership* comes from a browser-local record of submitted ids, with each item's status refreshed from the real API (`frontend/src/services/investigations.ts`, `getRecentInvestigations`); **there is no server-side list endpoint** | `frontend/src/services/investigations.ts`; `frontend/src/pages/InvestigationsListPage.tsx` (the empty state says so explicitly: *"The API currently has no list endpoint"*) |
| Hard-coded `/settings` | **Implemented** — three API keys shown as "Set", plus "OpenRouter", "BGE-M3", "pgvector", "v1" — all literals | `frontend/src/pages/SettingsPage.tsx:83-86,147-179` |
| Integrations page | **Static and not routed** | `frontend/src/routes.tsx:46-47` |
| Honest empty states / reasoning source / Graphify origin | **Implemented and verified** | `frontend/src/lib/reportAggregation.ts:130-176`; `frontend/src/pages/ReportPage.tsx:609-615` |
| Contract conformance frontend ↔ backend | **Implemented but unverified** | TypeScript types exist and match the 10-route surface; no automated conformance check exists, and `docs/api/API_CONTRACTS.md` omits the iframed `GET .../graphify` |
| `npm ci` safety | **Failing** | `package-lock.json` contains `node_modules/reactflow`; `package.json` does not declare it. `npm ci` refuses an out-of-sync lock — both Dockerfiles carry this risk |
| Reproducible from a clean checkout | **Missing** | `.env` is git-ignored → a fresh clone silently defaults to SQLite + `memory` repository + `heuristic` planner; without `SAMPLE_REPO_PATH` the test stage is skipped and the graph stage is `SKIPPED`; without `scripts/load_seeds.py` every report has zero history |
| CI | **Missing** | `D:\BugLens\.github` does not exist |
| Repository hygiene | **Failing** | V24 — 1 668 directories / 16.2 MB of `.buglens/graphify/` output plus 31 root PNGs, `artifacts/`, `.playwright-mcp/` and frontend test artefacts, all untracked **and not git-ignored**. A `git add -A` would commit all of it |

### 3.4 What the completed demo actually proves

**It proves:** a submitted bug produces a real, persisted, traceable investigation; the repository's
own test runner really executes and its output is really captured; Graphify really renders the
repository; a real model call is made and its provenance is recorded; localisation is deterministic
and cites real file/line/symbol; and the report honestly distinguishes facts, hypotheses, unknowns
and limitations.

**It does not prove:** that historical evidence informed the investigation (the corpus and the
repository are different applications — V23); that the verdict is verified (V11 returned
`NEEDS_REVIEW` on a fully successful run); that any result is tied to a revision (`commit_sha` is
`null`/empty throughout — V11, V17–V19); that the analysis is reproducible (the working tree differs
from the pinned commit — V18); or that the demo survives a clean checkout (§3.3, frontend).

**Second run reproducibility:** the pipeline is deterministic except for the model stage, and the
model stage is *labelled* as such — the `plan` step summary states the model and latency, and the
report carries `llm_calls`. So a second run is comparable, but **not identical**, and the
deterministic stages are reproducible only while `sample_repo` is unmodified.

---

## 4. Source hierarchy and reconciled documentation conflicts

### 4.1 The hierarchy actually applied

1. `docs/MASTER.md` — governs architectural decisions and scope.
2. `docs/TECHNICAL_ARCHITECTURE.md` — governs technical detail, interfaces, failure modes.
3. `BugLens_Complete_Project_Context.md` — product context and milestone intent.
4. Accepted ADRs in `docs/decisions/` — refine the above, where they speak.
5. **Verified implementation evidence** — determines how the design was actually refined in
   practice. Where it conflicts with 1–4, the conflict is recorded, not silently applied.

### 4.2 Conflict register

Every row is a real contradiction found in this session. `MASTER.md` is not edited — the phase brief
forbids rewriting canonical documents to match a plan.

| # | Canonical claim | Verified reality | Severity | Required action |
|---|---|---|---|---|
| C1 | `MASTER.md:7`, `TECHNICAL_ARCHITECTURE.md:4` — *"Status: pre-implementation. Nothing in this system is built yet."* | The system is substantially built: 212 backend tests, a working API, a working frontend, a live end-to-end investigation | **High** — a reader following these documents will not know what exists | Update both status headers as the first commit of the next phase. Until then, treat this document's §3 as authoritative |
| C2 | `MASTER.md:743`, `TECHNICAL_ARCHITECTURE.md:27` — "LangGraph 1.2.12, fixed 5-node pipeline"; `:498` — `recursion_limit ≈ 25`; `:494` — super-step checkpoints | LangGraph is **not** the orchestrator. The pipeline is a straight-line function (`investigation_service.py:290-403`) on FastAPI `BackgroundTasks`. No checkpointing, no recursion limit, no conditional edges. `langgraph` is not even installed in the backend image | **High** — the resilience story is unclaimed | Decide (ticket 07 / 06) whether to adopt LangGraph properly or to amend the canonical documents to describe the straight-line pipeline honestly |
| C3 | `MASTER.md:1137` cites `docs/decisions/DEC-015-langgraph.md` | The file does not exist | Medium | Either write the ADR or remove the citation |
| C4 | `MASTER.md:700`, `TECHNICAL_ARCHITECTURE.md:176` — tree-sitter + `tree-sitter-language-pack` FINAL | The indexer uses Python `ast`. `tree_sitter_language_pack` is not a dependency | **High** — it is a headline differentiator | Decide (ticket 06) whether to adopt tree-sitter or amend the canonical documents |
| C5 | `MASTER.md:700`, `:869` — personalised PageRank FINAL | Zero `networkx` usage in the codebase | Medium | Same decision |
| C6 | `MASTER.md:791`, `:882` — missing-test detection is the flagship; coverage is the first Plane-B build item | Neither coverage nor missing-test detection exists in any form | **High** — the flagship capability is absent | Scope decision (ticket 06) |
| C7 | `MASTER.md:885` — "React 19 + Vite 8 + Tailwind v4" FINAL | React 18.3.1, Vite 5.4.21, Tailwind 3.4.14 | Medium | Amend the matrix; do not silently upgrade the frontend in the next phase |
| C8 | `MASTER.md:519-529`, `:807` — hardened Docker sandbox, no credentials in the sandbox | `docker/sandbox.Dockerfile` is absent; test execution inherits the full backend environment and runs as root | **High — a live security gap** | Isolation decision (ticket 08) is **P0-blocked for the slice that executes code** |
| C9 | `docs/architecture/system_architecture.md:3-4` — "only the folder layout and the `/api/v1/health` endpoint exist today" | 10 API operations, 212 tests, a working frontend | High | Update |
| C10 | `docs/workflows/investigation_workflow.md:3` — "Status: **Planned**" | The workflow runs end to end | High | Update |
| C11 | `AGENTS.md:8,46,79,160,169` and `retrieval/README.md:95-98` — SQLite + FTS5 runtime | `retrieval/db.py:65-71` rejects any non-Postgres DSN; no SQLite code path exists | **High — it sends the next agent to the wrong database** | Update `AGENTS.md` and `retrieval/README.md` to cite ADR-0007 |
| C12 | `docs/IMPLEMENTATION_REPORT.md` (2026-10-14), `frontend/README.md:3-5` ("No components exist yet") | Pre-implementation snapshots | Medium | Update or archive |
| C13 | `docs/api/API_CONTRACTS.md` §3/§5/§8 | §3/§5 say planning is *synchronous* (it is a background task); `InvestigationCreateRequest.sources` is missing from the §3 field table; §8c/§8d claim 404 `VALIDATION_ERROR` but the code raises `NOT_FOUND`; the documented 422 `UNPROCESSABLE_ENTITY` is never raised; the iframed `GET .../graphify` endpoint is undocumented | Medium | Update with the contract-change checklist already mandated by `AGENTS.md` |
| C14 | `docs/decisions/0006-demo-runtime.md` — SQLite + FTS5 demo runtime | Superseded for retrieval by ADR-0007; the code no longer supports it | Medium | ADR-0007 already says so; annotate ADR-0006 with the supersession |
| C15 | `sample_repo/README.md:13,35,38` — references `inputs/history/historical_records.jsonl`, `inputs/source_manifest.json`, `reports/baseline_commit.md`, `scripts/verify_fix.py` | `inputs/issues/`, `inputs/history/` and `scripts/` are **empty directories**; `reports/` holds two hand-authored JSON files | **High — the fixture's own provenance is missing, which is exactly what Case A needs** | Restore or remove the references |
| C16 | `docs/DEMO_REMAINING_WORK_PLAN.md:199` — "All 56 tests pass; `ruff check` clean" | 212 tests pass; `ruff check` reports **102 errors** | Low | Bring ruff to zero in the next phase's first hour |

### 4.3 Reconciled position

- **Architectural decisions in `MASTER.md` remain in force** unless the evidence in §3.3 contradicts
  the *implementation* of them, not their rationale. Nothing in this audit re-opens a rejected
  architecture; see §8.2.
- **Status claims** in §1 of both canonical documents are superseded by §3.3 of this document.
- **Runtime**: ADR-0007 governs retrieval. The live `.env` contradicts it — that is ticket 07.

---

## 5. Product goals, assumptions, non-goals and scope boundaries

### 5.1 Goals (unchanged, from `MASTER.md` §5)

1. Cited evidence, structurally emitted — the harness emits the identifier it retrieved; the model
   never authors one. **Currently not enforced** (§3.3).
2. Deterministic facts beat model inference — anything computable is computed. **Currently true for
   `test_outcome`, false for `verification_status`.**
3. Every claim is traceable to a Jira issue, a commit, a diff, or a coverage report. **Currently
   traceable to a file/line/symbol; not to a commit or a coverage report.**
4. Suggest, never destroy. Human approval before anything consequential. **Currently structurally
   present but with no review-queue write path.**
5. Prove it with numbers. Every capability ships with the measurement that justifies it. **Not met —
   the evaluation harness does not measure what it claims.**

### 5.2 Non-goals (unchanged, from `MASTER.md` §6 and `TECHNICAL_ARCHITECTURE.md` §14)

Not a Jira replacement · not a coding agent · not an APM product · no microservices, Kubernetes,
message bus, second database or custom vector store · no fine-tuned model · no auto-closing or
auto-assigning · no semantic knowledge graph, GraphRAG or LLM-extracted relationships · no
autonomous merge or deploy · no graph database · no component dependency graph · no static call
graph · no LSP/pyright in the core localisation path.

### 5.3 Assumptions this specification makes

| # | Assumption | Confidence | If wrong |
|---|---|---|---|
| A1 | The 24-hour window is **one developer with agent assistance**, not a four-person team | Stated by the brief | Re-scope P0 (ticket 06) |
| A2 | PostgreSQL is reachable in the delivery environment (Docker is available on the dev machine per ADR-0007's context) | High — ADR-0007 states Docker Desktop and WSL2 are installed and working | Ticket 07 must decide the fallback |
| A3 | The evaluation dataset's licence permits use, derived-artefact redistribution and embedding | **Unverified** — the dataset has not been identified or inspected | Criteria B1/B8, assessed in ticket 11; action H6 |
| A4 | The BL-001..BL-013 seeded defects in `sample_repo` are the intended Plane-B fixture | High — `sample_repo/DESIGN_PLAN.md`, `IMPL_LOG.md`, commit message | A different fixture is needed |
| A5 | An OpenRouter free-tier key is available for the demo path | Observed set in `.env` (73 chars) | The heuristic planner path carries the demo; the report must keep labelling which ran |
| A6 | No new external service (Jira/Confluence/GitHub credentials) can be provisioned inside the window | Medium | Ticket 10 may need to widen |
| A7 | The canonical documents may be **edited** in the next phase (this phase forbids it) | High — the phase brief's prohibition is scoped to planning | If still forbidden, the conflicts in §4.2 stay live |

### 5.4 Scope boundary of this specification

**In:** the next delivery's scope, technical direction, contracts, dependencies, verification and
acceptance criteria.
**Out:** implementing any of it; rewriting the canonical documents; changing the schema; creating
target-repository tests or candidate patches; committing, pushing, merging or deploying; any
external Jira/GitHub write.

---

## 6. Immediate delivery target and prioritisation rationale

> **RATIFIED (human decision, 2026-10-20).** The eight P0 items below are the delivery scope for
> the next phase. P1 is included only if the critical path stays green; P2 is deferred. The cut
> order in §6.6 is binding. The reasoning is preserved below so the decision can be re-argued if
> the evidence changes.

### 6.1 The shape of the problem

`MASTER.md` §24 sets a hackathon scope of ~21 hours with three tiers. But that tiering was written
for a system with **zero** implemented subsystems (C1). The current codebase is not "a demo missing
tiers 2–3"; it is a demo whose Plane A↔Plane B connection does not exist, whose verdict is
hard-wired, whose evidence is not pinned, and which cannot be reproduced from a clean checkout.
**Adding capability on top of that stack would multiply claims that are already unsupported.**

So the priority order is inverted relative to the upstream tiering: **make the existing slice true
before making it bigger.**

### 6.2 P0 — Required for a defensible next delivery

> *One bug, one pinned revision, one honest verdict, reproducible from a clean checkout.*

| # | Item | Why P0 | Evidence it fixes |
|---|---|---|---|
| **P0.1** | **Pin the revision end to end.** A real repo SHA on the investigation, on every `CodeEvidence`, on every `TestRun`, and in the report; and a working tree that provably matches it. | Every claim in the product is scoped to a revision. Without it, "PASSED" describes an unknown tree — which is exactly what happened (V18, V11). | C15, §3.3 "Pinned repository revision", "Working tree ≠ pinned commit" |
| **P0.2** | **Repair the corpus ↔ repository relationship.** The retrieval corpus must reference files that exist in the analysed repository, so a historical match can seed localisation. | The product's central claim is *history informs the current-code investigation*. Today the corpus is a "shop" and the repo is "tinyroute" — zero overlap. **Case A is impossible.** | V23, C15 |
| **P0.3** | **Make retrieval actually run, and say so honestly.** Point the default configuration at PostgreSQL; make the "retrieval did not run" state distinct from "retrieval found nothing" in both the API and the report. | The retrieval plane is disabled by the project's own `.env`, and the report currently claims a successful empty search (`ok: true` with a populated `failures` list). | V11, V15, §3.3 `RetrievalDiagnostics.ok` |
| **P0.4** | **A real deterministic verification policy.** Replace `verification_status or NEEDS_REVIEW` with a pure function over validated facts and a versioned policy snapshot, producing `VERIFIED` / `NOT_VERIFIED` / `NEEDS_REVIEW` / `BLOCKED` with a stated reason. | `VERIFIED` and `NOT_VERIFIED` are unreachable today. A verdict that can only ever be "needs review" is not a verdict. | §3.3 "Real verification status" |
| **P0.5** | **A dataset-agnostic evaluation harness with a reproducible baseline.** A `DatasetAdapter → NormalisedRecord → Metrics` contract, fixed metric definitions (precision is a true intersection ratio), real negatives, a frozen corpus + policy + expected-results set, and a demo-regression check. **No corpus is prescribed** — a provisional adapter over the current synthetic seed corpus demonstrates the harness; the real dataset arrives via tickets 11 → 12. | No capability claim is falsifiable without it, and the recorded `Recall@10 = 1.000` is not reproducible. `MASTER.md:886` (A6) makes evaluation a first-class workspace. The harness must not be rewritten when the dataset changes. | §3.3 evaluation rows; ticket 10 |
| **P0.6** | **A reproducible clean-checkout path.** One documented command sequence from a fresh clone to a running system with seeded data; the `.env` template that actually works; `npm ci` unblocked; the 16.2 MB of untracked artefacts git-ignored or removed. | A delivery that only the author can reproduce is not a delivery. There is no CI, and the recorded vitest/E2E evidence is stale or invalid. | V24, §3.3 frontend rows, C13 |
| **P0.7** | **Test-execution isolation, or an honest disclosure of its absence.** Minimum viable: a hard allow-list of analysable repositories (the pinned sample only), an explicit environment allow-list instead of `env=os.environ.copy()`, no network where feasible, and a report limitation that names the posture. Target: a hardened Docker per task. | The analysed repository's code currently executes as root with the orchestrator's credentials. This is the one finding that is a live security gap rather than a missing feature. | C8, §3.3 "Test-execution isolation"; ticket 08 |
| **P0.8** | **Correct the canonical documents' status claims** (C1, C9, C10, C11, C13, C15, C16) and bring `ruff check` to zero. | The next agent's first act will be to read `MASTER.md`. It currently says nothing is built. | §4.2 |

**P0 exit criteria:** the P0 acceptance criteria in §17.3, all of them observable and reproducible.

### 6.3 P1 — Include if the critical path remains safe

| # | Item | Why P1 | Cut if… |
|---|---|---|---|
| P1.1 | Correct exit-code classification (`2`/`5` → `INCONCLUSIVE`; collection errors distinguished from failures) | Makes "FAILED" mean *the tests failed*, not *something went wrong*. Directly strengthens the honesty claim. | the P0.7 isolation work overruns |
| P1.2 | Widen the test runner from the hard-coded `tests/test_blueprints.py` to the repository's own suite, with the command chosen from repository evidence | Today one file is executed. `MASTER.md:779` requires the repo's own runner. | the chosen command is not deterministically derivable from the pinned tree |
| P1.3 | Persist the Graphify edges into `code_nodes` / `code_edges` with `graph_version` = repo SHA and `source = observed_graphify` | Turns the working Graphify integration into the provenance-carrying edge table `MASTER.md:567-582` specifies. Two of the named Graphify gaps become fillable. | the schema change cannot be landed with a migration in the window |
| P1.4 | Persist the AST index (`code_nodes`) so localisation results carry a stable, re-checkable identity | The index is recomputed on every run and its results are not addressable afterwards. | P1.3 has not landed |
| P1.5 | Reconcile the model's `unknowns` with the deterministic results, so the report cannot state an unknown that the run has since answered | V11: *unknowns* says "Current test output or failure reason" after the test had passed. A self-contradicting report undermines the product's core promise. | the reconciliation changes the contract shape and the window is tight |
| P1.6 | A real review-queue write path (accept / reject / abstain) against the already-declared `review_decisions` table | Closes the loop from *suggestion* to *decision* and gives `MASTER.md:838` a real anchor. | P0 is not green |
| P1.7 | Seed the sample repository's missing fixture files (`inputs/history/historical_records.jsonl`, `inputs/source_manifest.json`, `reports/baseline_commit.md`) and give `sample_repo` a second commit | Without a history there is no fail-before / pass-after, and the fixture's documented provenance is missing (C15). | P0.2 is not green |

### 6.4 P2 — Deferred

| # | Item | Why deferred |
|---|---|---|
| P2.1 | Coverage instrumentation and `coverage_map` | `MASTER.md:882` calls it the first Plane-B build item, and it genuinely is the input to three capabilities. But it needs a new dependency, a schema table, an adapter per tool, and a history that does not yet exist. **The prerequisite is P0.1 + P1.7, not a decision.** |
| P2.2 | Missing-regression-test detection (`none`/`partial`/`covered`) | Depends entirely on P2.1. `MASTER.md:791` calls it the flagship capability; the prerequisite chain is coverage → history → detection |
| P2.3 | Coverage-guided test generation | Depends on P2.2 |
| P2.4 | Personalised PageRank ranking | `MASTER.md:869` calls it FINAL, but it needs a persisted file-dependency graph (P1.3/P1.4) and a demonstrated benefit over the current term-overlap ranking. `MASTER.md:896` requires demonstrated value |
| P2.5 | `tree-sitter` adoption | A real improvement in symbol extraction fidelity and language coverage, but the current `ast`-based indexer works for the fixture. It is a P1.4 enabler, not a headline |
| P2.6 | Duplicate / regression / triage / release-risk detection | Seven of eight historical-intelligence capabilities are absent (P2-grade work in `MASTER.md` terms), but the *measurement* that would justify them (P0.5) is a prerequisite |
| P2.7 | Live Jira / Confluence / GitHub ingestion | The clients exist but are unwired; wiring them needs credentials and rate-limit headroom (A6) |
| P2.8 | LangGraph adoption for the pipeline | A real resilience improvement (checkpointing, resumability), but the current background-task pipeline demonstrably completes. The honest alternative — amend the canonical documents to describe what exists — is P0.8 |
| P2.9 | MCP read-only server | `MASTER.md:219`; a surface, not a capability |
| P2.10 | Real E2E (Playwright) coverage | Worth doing, but the recorded invalid E2E artefacts (V, §3.3) must first be deleted so nobody cites them |

### 6.5 Explicitly out of scope for this effort

- **Everything `MASTER.md` §20.3.12 rejects**: graph database (Neo4j/AGE), GraphRAG, semantic KG,
  LLM-extracted relationships, static call-graph construction, component dependency graph, LSP /
  pyright for the core, CrewAI / smolagents as the orchestrator, building our own patch generator,
  XGBoost release risk, auto-close / auto-assign, plain Docker as a *sole* security boundary, and
  autonomous merge or deploy. **Re-opening any of these requires an evidence-backed reason and an
  explicit human decision** (see §8.2).
- **Graphify as the system of record.** Graphify remains a *feed* into `code_nodes`/`code_edges`
  (`MASTER.md:723-729`, `TECHNICAL_ARCHITECTURE.md:4.4`).
- **Unlimited or unbounded test execution.** The runner stays allow-listed.

### 6.6 Cut order if the window is half spent

1. **P1.x** items, in the order P1.1 → P1.7.
2. **P0.5**'s *evaluation harness* work — keep the frozen corpus and the baseline number, defer the
   richer metrics.
3. **P0.7**'s *target* isolation (hardened Docker) — keep only the minimum viable posture and the
   honest disclosure. **Never cut the disclosure.**
4. **P0.4**'s `BLOCKED` status — keep `VERIFIED`/`NOT_VERIFIED`/`NEEDS_REVIEW`.
5. **P0.2**'s *richer* fixture restoration — keep the corpus ↔ repository alignment, drop the
   restored provenance files.

**Never cut:** P0.1 (pinned revision), P0.3 (honest retrieval state), P0.4 (a real verdict),
P0.6 (reproducibility), P0.7 (isolation **or its disclosure**), P0.8 (documentation truth). Those
are the properties that make the delivery defensible rather than impressive.

### 6.7 What the next delivery is judged on

**Not** on the number of features, and **not** on a retrieval score in isolation. It is judged on:

1. A reviewer who did not build it clones the repo, follows one documented command sequence, submits
   one bug, and gets a report.
2. Every "verified" in that report is backed by a real run record naming a command, a commit SHA,
   an exit code and captured output.
3. Every "historical match" in that report names a corpus record that exists and a file that exists
   in the analysed repository.
4. The report states plainly what did *not* happen — retrieval, coverage, patch generation — with a
   reason for each.
5. The same submission produces the same deterministic fields on a second run.

---

## 7. Current and target architecture

### 7.1 Current architecture, as verified

```
                    ┌──────────────────────────── orchestrator zone ────────────────────────────┐
  POST /investigations                                                    ┌──────────────────────┐
   → FastAPI BackgroundTasks                                               │  ai/llm/client.py    │
     → investigation_service.run_investigation_background                  │  OpenRouter (real)   │
       1 submit   → create row (PENDING)                                   │  + heuristic fallback │
       2 retrieve → retrieval.service.search_history()                     └──────────┬───────────┘
                   → ✗ Postgres-only; current .env = SQLite → FAILS             │
       3 localize → code_intelligence.symbols.localize  (Python `ast`)         │
                   → file + symbol + lines + reason                           │
       4 plan     → ai/llm → hypotheses + facts + unknowns        ┌───────────▼───────────┐
                   → labelled "source=llm · model · latency"       │  code_intelligence/   │
       5 graph    → graphify CLI subprocess → graph.html (real)   │  graph/  symbols/     │
                   → ✗ edges never loaded into the DB            │  test_runner/ (NO    │
       6 tests    → subprocess pytest, NO isolation, 1 file only  │  isolation at all)    │
                   → ✗ commit_sha = ""                          └───────────┬───────────┘
       7 report   → deterministic test_outcome; verification_status          │
                   → ALWAYS NEEDS_REVIEW                            ┌───────────▼───────────┐
                                                                      │  PostgreSQL 16        │
                                                                      │  (12 tables; pgvector │
                                                                      │   + tsvector + pg_trgm│
                                                                      │   — 5 tables unused)  │
                                                                      └───────────────────────┘
        ┌──────────────────────────┐         ┌────────────────────────────────────┐
        │  frontend/ React 18      │  fetch  │  sample_repo/ "tinyroute"          │
        │  real: investigation,     │◄───────►│  1 commit, dirty working tree      │
        │  report, metrics, graphify│         │  235 LOC, 13 tests, empty inputs/  │
        │  local: repos, lists     │         └────────────────────────────────────┘
        │  hard-coded: settings    │         ┌────────────────────────────────────┐
        └──────────────────────────┘         │  seed corpus "shop" — 500 docs     │
                                             │  ✗ zero overlap with tinyroute      │
                                             └────────────────────────────────────┘
                                             ┌────────────────────────────────────┐
                                             │  buglens_bug_corpus/ — 72 Flask     │
                                             │  records, labelled, ✗ never imported │
                                             └────────────────────────────────────┘
```

### 7.2 Target architecture for the next delivery (proposed)

```
  POST /investigations
   → FastAPI BackgroundTasks (unchanged; LangGraph is P2.8)
     1 submit   → investigation row, PINNED repo_sha            ← P0.1
     2 retrieve → retrieval.service (Postgres live)             ← P0.3
                 → "no match" vs "did not run" distinguished     ← P0.3
     3 localize → Python `ast` index (P1.4 persists it)          ← P1.4
                 → file + symbol + lines + sha + evidence_id    ← P0.1 / P1.4
     4 plan     → LLM or heuristic, provenance recorded          (unchanged, working)
     5 graph    → graphify CLI → edges → code_edges (graph_version=sha)  ← P1.3
     6 tests    → isolated runner (or disclosed posture)         ← P0.7
                 → run record: command, sha, exit code, stdout, timestamps
     7 report   → DETERMINISTIC verification policy              ← P0.4
                 → policy_snapshot recorded; verdict + reason
                 → facts reconciled with results                 ← P1.5
                 → limitations list every unavailable stage

  Frozen evaluation workspace (outside tests/)                   ← P0.5
   → corpus: 72 Flask records + 500 synthetic docs + real negatives
   → policy snapshot: versioned, reproducible
   → metrics: precision/recall/F1 with real negatives, localisation R@k,
              verification-integrity checks, demo regression check
```

### 7.3 What does **not** change

Modular monolith · one Postgres database · one FastAPI app · one React dashboard · the seven
pipeline stages and their keys · the shared contract models · the `shared/` error envelope · the
`BackgroundTasks` execution model · the Graphify CLI integration · the deterministic localisation
approach · the LLM/heuristic planner pair · the honest-empty-state UI convention.

---

## 8. Technical decisions: accepted, rejected, conditional, open

### 8.1 Accepted and still in force

Carried forward from `MASTER.md` / `TECHNICAL_ARCHITECTURE.md` / the ADRs, **not re-opened by this
audit**:

| Decision | Source | Status in code |
|---|---|---|
| Modular monolith, one Postgres system of record | `MASTER.md:682` (A1) | ✅ in force |
| Two planes over one store | `MASTER.md:683` (A2) | ✅ in force |
| Evidence harness between retrieval and every consumer | `MASTER.md:684` (A3) | ⚠️ `evidence_service.py` exists but performs no validation — **principle in force, enforcement missing** |
| One shared `PatchAgent` protocol, OpenHands SDK primary | `MASTER.md:685` (A4) | ❌ not built — ticket 09 |
| Orchestrator and sandbox physically separate | `MASTER.md:686` (A5) | ❌ not built — ticket 08 |
| Evaluation is a first-class workspace outside `tests/` | `MASTER.md:887` (A6) | ⚠️ `scripts/evaluate_retrieval.py` exists but is broken — ticket 10 |
| The repo's own runner is the only producer of pass/fail | `MASTER.md:746`, `:879` | ✅ in force, but only one file is run |
| The harness emits the identifier; the model never authors one | `MASTER.md:677` (principle 6), `:575` (D12) | ❌ **not enforced** — see P0.4/P1.5 |
| Deterministic before agent | `MASTER.md:672` (principle 2) | ⚠️ true for `test_outcome`, false for `verification_status` |
| Evidence before inference; no LLM-extracted relationships | `MASTER.md:670` (principle 1) | ✅ in force |
| Isolate untrusted code; never weaken the sandbox for a deadline | `MASTER.md:807`, `:198-213` | ❌ **violated in practice** — P0.7 |
| Human approval at four boundaries; never autonomous merge | `MASTER.md:629-634`, `:856` | ⚠️ structurally declared, no write path — P1.6 |
| Idempotent writes for a resumable workflow | `MASTER.md:291-292` | N/A today (no checkpointing) |
| PostgreSQL + pgvector + tsvector + pg_trgm; no second datastore | `MASTER.md:826-837` | ✅ in force |
| RRF for fusion; rerank only the top 20–30 | `MASTER.md:259`, `:837` | ✅ in force (candidate_limit 50, rerank off by default) |
| Coverage comes from the repo's native tool, never an imposed one | `MASTER.md:882` | N/A — coverage absent |
| Missing-test detection is coverage + git, not graph | `MASTER.md:791`, `:881` | N/A — absent |
| Test selection is coverage + execution history, never graph proximity | `MASTER.md:795`, `:882` | ✅ honoured (no graph-driven selection exists) |
| Patch agent never runs tests, never touches Jira, never commits/pushes/merges | `MASTER.md:750-752` | N/A — not built |
| Abstention and blocked execution are legitimate outcomes | `MASTER.md:637`, `:1069` | ⚠️ partially — retrieval abstains honestly; blocked execution has no status |
| 1-hop graph context, ≤2–3k token budget | `MASTER.md:440-444` (D5) | N/A — no graph context yet |
| Provenance on every edge (`source`, `observed_at`, `graph_version`, `confidence`, `evidence_id`) | `MASTER.md:441-443` | N/A — no edges persisted; target schema specified in `MASTER.md:567-582` |

### 8.2 Rejected — do not re-open without an evidence-backed reason and an explicit decision

| Rejected | Why | Where |
|---|---|---|
| Graph database (Neo4j / Apache AGE / any) | Microseconds on an indexed adjacency table; AGE immature; the one full static-analysis attempt OOM'd | `MASTER.md:720-735`, `:920` |
| GraphRAG / community summaries | 77× tokens; de-biased win rates reverse; destroys per-fact provenance | `MASTER.md:924` |
| Semantic KG / LLM-extracted triples | 0.48–0.70 hallucination; relational claims P=0.092 | `MASTER.md:922` |
| Static call-graph construction | ~12% of real edges missed; OOM'd on 14% of a dataset | `MASTER.md:928` |
| Component dependency graph | Requires build-graph extraction; rejected by Facebook for scale | `MASTER.md:930` |
| LSP / pyright for core localisation | Crawls the workspace, needs Node; localisation needs ranking, not resolution | `MASTER.md:929` |
| Graph-driven test selection | Proximity to a change is anti-correlated with breakage | `MASTER.md:931` |
| Building our own patch generator | Zero differentiation; an entire product surface | `MASTER.md:927` |
| `smolagents` / CrewAI as the orchestrator | Wrong abstraction for a fixed-node pipeline | `MASTER.md:926` |
| XGBoost release risk | ~30 releases cannot train it | `MASTER.md:934` |
| Auto-close / auto-assign / LLM-as-sole-judge | Project's own measured avoid list | `MASTER.md:935` |
| Autonomous merge or deploy | Permanently out of scope | `MASTER.md:856` |
| "PyAgent" | Not identifiable — 10+ unrelated projects | `MASTER.md:924` |

**Graphify's conditional role** (`MASTER.md:723-729`, `TECHNICAL_ARCHITECTURE.md:4.4`) is unchanged:
a *feed* into `code_nodes`/`code_edges` for change-impact analysis only, **never** the system of
record, and its two named gaps (no native test-to-code edges, no git SHA recording) remain open.

### 8.3 Conditional

| Decision | Condition | Current state |
|---|---|---|
| Cross-encoder reranking | Enabled only for the top 20–30 candidates; off by default | Implemented, disabled, untested |
| Graphify as a change-impact feed | Only where the edge table cannot supply the relation | Implemented as a renderer; **not** loaded into the DB |
| `smolagents` as the patch-agent fallback | Only if the Python 3.12 upgrade is blocked | Not installed; Python is 3.11.7 |
| gVisor / remote-VM isolation tiers | Production posture; on-ground is hardened Docker | Neither built |
| Confluence real REST | Only if credentials exist; simulated pages otherwise | Simulated path in force |
| Live Jira / GitHub clients | Only with credentials and rate-limit headroom | Written, unwired |

### 8.4 Ratified by human decision (2026-10-20)

| # | Decision | Resolution |
|---|---|---|
| **O1** | What ships in the 24-hour window | **The eight P0 items in §6.2.** P1 only if the critical path stays green; P2 deferred; §6.6 is the cut order |
| **O2** | Canonical runtime | **PostgreSQL-first.** The SQLite `DATABASE_URL` default is dropped; SQLite retrieval no longer exists in code and must not survive in configuration. "Found nothing" and "did not run" become distinct states; `RetrievalDiagnostics.ok` must not be `true` when `failures` is populated |
| **O3** | Isolation posture for test execution | **Minimal viable isolation plus mandatory honest disclosure.** An explicit environment allow-list replaces `env=os.environ.copy()`; no orchestrator credential reaches the child; only the pinned repository may be executed; the report names the posture actually used. The hardened Docker tier is deferred, and its absence must be visible in the product |
| **O4** | Whether delegated patch generation is in scope | **SUPERSEDED 2026-10-21 — now IN scope.** The Phase 2 PM decision (`docs/PHASE2_PM_DECISIONS.md` §5.1) brings patch generation, change-impact analysis, the graphical repository view and the draft-PR flow into the delivery, with the `PatchAgent` protocol, the OpenHands SDK and the sandbox invariants specified against the verified SDK surface. The Python floor and the sandbox tier remain open (O-4, O-1) |
| **O5** | The evaluation strategy | **Dataset-agnostic and fixed.** The harness contract is `DatasetAdapter → NormalisedRecord → Metrics`; selection criteria B1–B8 and repository criteria C1–C6 are in §18.3–§18.4; the gate set is in §18.6. **No corpus is selected in this phase** — a real Kaggle dataset is being obtained, assessed (ticket 11) and then selected (ticket 12) |

### 8.5 Still open

| # | Decision | Wayfinder ticket |
|---|---|---|
| **O6** | Whether the canonical documents are amended or the code is changed to match them for **LangGraph, tree-sitter, PageRank and the React 19 / Vite 8 / Tailwind 4 stack** (the runtime half is settled by O2) | Falls out of O1 / P0.8; recorded as Slice 0's wording decision |
| **O7** | Which **dataset and derived repository** become the frozen evaluation set | *Which dataset and derived repository become the frozen evaluation set?* (ticket 12), blocked by *Obtain and inspect the candidate evaluation dataset…* (ticket 11) |
| **O8** | Whether the **existing** Flask corpus, `sample_repo`, synthetic seed documents and generated negatives are retained, replaced, extended or dropped as supplementary fixtures | Decided in the same ticket as O7, per artefact, with a stated reason |
| **O9** | The **licence and provenance** of the candidate dataset, and whether derived code, adapted test files and embedded vectors may be redistributed inside the repository | Criterion B1 / B8, assessed in ticket 11 |
| **O10** | Whether **live Jira / Confluence** ingestion becomes P0-relevant once the dataset's shape is known | Depends on O7 |
| **O11** | **Is Docker available?** Verified 2026-10-21: **Docker is NOT installed** on the development machine, contradicting ADR-0007's context. No `DockerWorkspace` for the patch agent, no `docker compose up` for PostgreSQL, no hardened test sandbox | **BLOCKER — project owner** (PM decision O-1) |
| **O12** | **Which target repository receives the draft PR?** `sample_repo` has no git remote | **project owner** (PM decision O-2) |
| **O13** | **Which patch-agent SDK** — `openhands-sdk` 1.57.0 (Python ≥3.12) or `smolagents` 1.26.0 (Python ≥3.10)? | **project owner** (PM decision O-3) |
| **O14** | **What exactly does `VERIFIED` assert?** The candidate rule is PM decision §5.3: a specific test, at a specific revision, that actually ran, passed, and was neither skipped nor modified since the baseline | **project owner** (PM decision O-4) |

### 8.6 Open questions carried from `MASTER.md` that this phase does not close

| # | Item | Status |
|---|---|---|
| U1 | What fraction of BugLens' own bugs are locator-free (`MASTER.md:941`) | **Open** — answered by the O7 measurement, not assumed |
| U2 | Base rate of test-adding bug-fix commits (`MASTER.md:942`) | **Open** — no published figure exists; a contribution if measured |
| U3 | runc advisories from Nov 2025 (`MASTER.md:943`) | **Open** — only relevant once the Docker tier is built (deferred) |
| U5 | `langgraph==1.2.12` not confirmed on PyPI (`MASTER.md:945`) | **Moot** — LangGraph is not the orchestrator (ticket 01) and the installed version is 1.2.15 |
| U7 | OpenHands SDK requires Python ≥3.12 (`MASTER.md:947`) | **Deferred** — patch generation is out of scope (O4) |
| U8 | Can the corpus support localisation measurement at all (`MASTER.md:948`) | **Open** — this is precisely what O7 must answer |
| U9 | DEC-018 test infrastructure still Draft (`MASTER.md:949`) | **Open** — no such file exists in the repository |

---

## 9. End-to-end workflow and state-transition requirements

### 9.1 Stages and legal transitions (proposed)

The seven stage keys are **fixed** — `submit`, `retrieve`, `localize`, `plan`, `graph`, `tests`,
`report` (`shared/api_contracts/models.py:100-106`). The pipeline executes by key, so a stage can
never be updated through another stage's position. That design is good and must be preserved.

| # | Stage | Produces | Today | Required next |
|---|---|---|---|---|
| 1 | `submit` | investigation row + pinned `repo_sha` | row only | row + pinned SHA, resolved from the repository's actual HEAD, or an explicit `BLOCKED` reason |
| 2 | `retrieve` | ranked `HistoryMatch[]` + `RetrievalDiagnostics` | works; disabled by default config | live by default; **`no-match` ≠ `did-not-run`** |
| 3 | `localize` | `CodeLocation[]` with file/symbol/lines/reason | works | + `commit_sha` + `evidence_id` |
| 4 | `plan` | `facts` / `hypotheses` / `unknowns` + provenance | works | + reconciliation with later stages (P1.5) |
| 5 | `graph` | Graphify artefact + `GraphifyMetaResponse` | works | + edges persisted with `graph_version` (P1.3) |
| 6 | `tests` | `TestRun` | works, unisolated, 1 file | isolated or disclosed; wider command; correct outcome classification |
| 7 | `report` | `ReportResponse` | works | + real `verification_status` + policy snapshot |

**Legal stage transitions** (`StepStatus`, `shared/enums/status.py:28-33`):
`PENDING → RUNNING → DONE | FAILED | SKIPPED`. A stage may go `RUNNING → SKIPPED` only with a
recorded reason. `SKIPPED` is the correct status for a stage that could not run — and it must
appear in the report's limitations.

**Legal investigation transitions** (`InvestigationStatus`, `:19-25`):
`PENDING → RUNNING → COMPLETED | FAILED | BLOCKED | NEEDS_REVIEW`.

**Required corrections to the current behaviour:**

1. `BLOCKED` and `NEEDS_REVIEW` are declared but never set as an `InvestigationStatus`. They must
   become reachable: `BLOCKED` when a prerequisite (a repository, a runner, the store) is
   unavailable, `NEEDS_REVIEW` when the deterministic policy cannot decide.
2. **The watchdog must not be shorter than the work it supervises.** Currently 300 s
   (`investigation_service.py:322`) versus the Graphify CLI's 300 + 180 s
   (`code_intelligence/graph/graphify_adapter.py:38-39`). Either the watchdog deadline rises or
   the Graphify budget falls. A healthy-but-slow run must not be reported as `FAILED`.
3. **A stage that did not run must never be summarised as if it did.** Today `retrieve` summarises
   *"No historical matches found."* even when the store was unreachable. The summary must be
   derived from the diagnostics, not from the result count.

### 9.2 Idempotency and persistence

- Every write in a stage must be idempotent, because `BackgroundTasks` may be re-entered and
  because a future LangGraph adoption will re-run side effects on resume (`MASTER.md:291-292`).
  The natural key today is the investigation id + stage key.
- The `plan` stage's `llm_calls` (migration `0005`) must not duplicate on retry.
- The Graphify artefact path is derived from the investigation id
  (`backend/app/services/investigation_service.py:586-611`), which is already idempotent by
  construction — preserve that.

### 9.3 Where models are allowed to act

| Stage | Model allowed | Model forbidden |
|---|---|---|
| `retrieve` | — | any judgement |
| `localize` | — | naming a file or function (it does not today — `ai/prompts/planner_prompt.py:20-22`) |
| `plan` | write `facts`/`hypotheses`/`unknowns` prose; **select** from the supplied evidence | author an identifier; assert a file:line that was not supplied; set a hypothesis to `SUPPORTED` without grounding (`ai/llm/client.py:128-130`) |
| `graph` | — | — |
| `tests` | — | choosing or widening the command; interpreting the result |
| `report` | — | decide the verdict; mark a stage as run |

---

## 10. Input/output contracts for each capability

All contracts below are **existing** (`shared/api_contracts/models.py`, verified live) unless marked
**PROPOSED**. Proposed contracts are labelled so an implementation agent does not mistake them for
what exists.

### 10.1 Stage 1 — Bug intake

| Field | Content |
|---|---|
| **Capability** | Accept a bug report, validate it, create an investigation |
| **Purpose** | The only entry point into the system |
| **Starting status** | **Implemented and verified** (V7, V8) |
| **Input** | `POST /api/v1/investigations`, body `InvestigationCreateRequest` (`models.py:60-89`) — `title` (1–200), `description` (1–10 000), `repro_steps?` (≤5 000), `stack_trace?` (≤20 000), `source` (`SourceType`, default `MANUAL`), `jira_key?` (pattern `^[A-Z][A-Z0-9]+-\d+$`), `repo_url?` (must be `http(s)://`), `commit_sha?` (pattern `^[0-9a-fA-F]{7,40}$`), `sources?` (≤6, case-insensitive, `None` = all) |
| **Validation** | `extra="forbid"`, `str_strip_whitespace=True` (`models.py:29-32`); blank `repro_steps`/`stack_trace` → `None`; unknown source name → 400 |
| **Processing** | `investigation_service.create_investigation` → row (`PENDING`) → `BackgroundTasks` dispatch |
| **Selected approach** | As implemented — unchanged. **PROPOSED:** resolve the pinned SHA server-side from the configured repository when `commit_sha` is absent, rather than leaving it `null` |
| **Alternatives** | Accepting `repo_path` in the request — **rejected**: the analysed repository must come from server configuration, never from the caller, or the allow-list is bypassable |
| **Dependencies** | `shared/api_contracts`, `backend/app/api/v1/investigations.py`, `backend/app/repositories/investigation_repository.py` |
| **Output** | `201` + `InvestigationSummary` (`models.py:117-124`): `id`, `status`, `verification_status`, `repo_url`, `commit_sha`, `created_at`, `updated_at` |
| **Expected behaviour** | Normal → 201 + background run. Bad body → **400** with the shared envelope, not 422 (`backend/app/main.py:62-69`). Unknown id → `NOT_FOUND` |
| **Acceptance criteria** | `POST` with an extra field → 400 `VALIDATION_ERROR` (V8); `POST` valid → 201 with `status="PENDING"` (V7); `POST` with `commit_sha` absent → `commit_sha` is the resolved repository HEAD, not `null` (PROPOSED) |
| **Verification** | `backend/tests/test_investigations.py`; V7/V8 |
| **Evidence** | `backend/app/api/v1/investigations.py`; `shared/api_contracts/models.py:60-89` |
| **Priority** | Existing; the SHA resolution is **P0.1** |
| **Risks / limitations** | The `repo_path` rejection is correct and must not be relaxed |
| **Owner / handoff** | Backend |

### 10.2 Stage 2 — Evidence gathering (historical retrieval)

| Field | Content |
|---|---|
| **Capability** | Retrieve historical defect evidence for a bug report, with provenance and diagnostics |
| **Purpose** | Supply the historical context that makes the investigation more than a code read |
| **Starting status** | **Implemented but unverified** (Postgres not running in this environment); **disabled by the project's own default configuration**; 7 of 8 historical-intelligence capabilities **Missing** |
| **Input** | Bug title + description; `sources` filter; `top_k` (1–50, default 10); `investigation_id` (optional). `SearchRequest` (`models.py:237-252`) |
| **Validation** | `extra="forbid"`; query 1–4 000 chars; `top_k` 1–50 |
| **Processing** | clean+embed → pgvector cosine top-K ∧ `ts_rank` keyword ∧ `pg_trgm` fuzzy → weighted RRF (k=60, weights 1.0, candidate_limit 50) → optional cross-encoder rerank on the head → threshold. `retrieval/hybrid_search/search.py` |
| **Selected approach** | ADR-0007: PostgreSQL + pgvector + tsvector + pg_trgm + local `sentence-transformers/all-MiniLM-L6-v2` (dim 384), RRF fusion, reranker off by default, deterministic TF-IDF fallback when embeddings are unavailable. **Unchanged** — it is correct and it is wired |
| **Alternatives** | SQLite + FTS5 (ADR-0006) — **superseded**; the code no longer supports it. A second vector store — rejected (`MASTER.md:837`). Re-enabling reranking by default — rejected on latency grounds (`MASTER.md:259`) |
| **Dependencies** | `database/schema.sql`; `retrieval/embeddings/`; `retrieval/hybrid_search/`; `retrieval/reranking/`; the seeded corpus |
| **Output** | `SearchResponse` (`models.py:274-293`) — `results: list[HistoryMatch]`, `retrieval_methods`, `reranker`, `embedding_backend`, `sources_requested`, `sources_searched`, `sources_unavailable`, `fused_candidates`, `failures`, `elapsed_ms`, `generated_at`. `HistoryMatch` (`models.py:143-169`) carries `record_id`, `title`, `source_url`, `source_type`, `score`, `snippet`, `synthetic`, `affected_files`, `external_id`, `space`, `component`, `section`, `root_cause`, `resolution`, `source_modified_at`, `rerank_score` |
| **Expected behaviour** | Match → ranked results with `score` and `affected_files`. **No match → `results: []` with `failures: []` and `retrieval_methods` naming the retrievers that ran.** Store unavailable → `results: []` with a populated `failures` and `sources_unavailable` — **and a distinct, non-`ok` state** (PROPOSED) |
| **Acceptance criteria** | (a) With Postgres running and the corpus loaded, a query about a seeded topic returns ≥1 result whose `record_id` exists in `indexed_documents`; (b) with the store unreachable, the response is distinguishable from "found nothing" — **the current `ok: true` + populated `failures` fails this**; (c) `affected_files` in a returned match name files that exist in the analysed repository — **currently impossible** (V23); (d) a synthetic match is labelled `synthetic: true` |
| **Verification** | `retrieval/tests/test_search.py` (5 DB-backed tests, currently skipped); `retrieval/tests/test_rrf.py`; `retrieval/tests/test_tfidf.py`; `retrieval/tests/test_service.py`; V15 |
| **Evidence** | `retrieval/`; `docs/wayfinder/research/retrieval-data-audit.md` |
| **Priority** | **P0.3** (make it run, make it honest), **P0.2** (corpus ↔ repository alignment), **P0.5** (measurement) |
| **Risks / limitations** | The `all-MiniLM-L6-v2` model is downloaded at runtime (~90 MB) — a first-run network dependency. The RRF weight misalignment defect (§3.3) must be fixed before the hybrid numbers mean anything |
| **Owner / handoff** | Retrieval (backend-adjacent) |

### 10.3 Stage 3 — Investigation and code localisation

| Field | Content |
|---|---|
| **Capability** | Identify candidate source files and functions, with a stable reference and an explanation |
| **Purpose** | Point the investigation at code, deterministically, with a traceable reference |
| **Starting status** | **Implemented and verified** (V11: 5 locations across 3 files with real line ranges). **Missing:** confidence, `evidence_id`, commit SHA, persisted index, tree-sitter, PageRank, structural chunking |
| **Input** | Bug title + description; optional `history_matches[].affected_files` as **hints**; the repository path (server configuration) |
| **Validation** | The repository path must resolve to the allow-listed sample repository; a caller-supplied path must be rejected |
| **Processing** | `code_intelligence/graph/builder.py:73` builds a file/class/function graph with the Python `ast` module; `code_intelligence/symbols/localize.py:192-195` scores candidates by weighted term overlap over symbol names, file paths and docstrings |
| **Selected approach** | Deterministic term-overlap localisation over an AST-derived symbol graph. **PROPOSED extension:** persist the graph with `graph_version` = repo SHA, add `commit_sha` + `evidence_id` to `CodeLocation` |
| **Alternatives** | LLM-named files — **already rejected in practice** (`ai/prompts/planner_prompt.py:20-22`) and must stay rejected. `tree-sitter` — a real fidelity improvement (P2.5). Personalised PageRank — needs a persisted dependency graph first (P2.4). Graph proximity for *test selection* — rejected upstream (`MASTER.md:795`) |
| **Dependencies** | `code_intelligence/graph/`, `code_intelligence/symbols/`, `code_intelligence/parsing/`; the pinned revision (P0.1) |
| **Output** | `CodeLocation` (`models.py:172-177`) — `file_path`, `symbol`, `start_line` (≥1), `end_line` (≥1), `reason`. **PROPOSED:** `commit_sha`, `evidence_id`, `confidence` |
| **Expected behaviour** | Normal → ranked candidate locations, each naming a file and a line range that actually exists. No candidate above threshold → an **empty list plus a limitation**, never a fabricated location. Unsupported language → the file is skipped and counted, and the count is surfaced |
| **Acceptance criteria** | (a) Every returned `start_line`/`end_line` exists in the file at the pinned SHA; (b) every returned `file_path` is under the repository root; (c) `reason` names the terms that matched; (d) with no signal, `code_locations == []` and a limitation states that nothing met the threshold |
| **Verification** | `code_intelligence/tests/test_localize.py`, `test_localization_seam.py`, `test_graph_builder.py`; V11 |
| **Evidence** | `code_intelligence/`; `docs/wayfinder/research/code-intelligence-audit.md` |
| **Priority** | Existing; SHA + `evidence_id` is **P0.1**; persistence is **P1.4** |
| **Risks / limitations** | Term overlap is a weak signal on real code; `MASTER.md:941` (U1) asks what fraction of BugLens's own bugs are locator-free, and that is still unmeasured — see ticket 10 |
| **Owner / handoff** | Code intelligence |

### 10.4 Stage 4 — Test selection and execution

| Field | Content |
|---|---|
| **Capability** | Run the repository's own test runner against a pinned revision and capture an auditable result |
| **Purpose** | Produce the only trustworthy evidence the product can offer: an actual test result |
| **Starting status** | **Implemented and verified** (V11: real command, real exit code, real captured stdout) — **but unisolated (security), hard-wired to one file, and mis-classifying non-failure exit codes** |
| **Input** | Pinned repository path + revision; the permitted command (allow-list); timeout (`TEST_TIMEOUT_SECONDS`, ≤60 s) |
| **Validation** | Command must match the allow-list (`code_intelligence/test_runner/allowlist.py`); the repository must be the allow-listed sample; the command must be repository-derived, never model-supplied |
| **Processing** | `subprocess.run([sys.executable, "-m", *tokens], shell=False, cwd=repo, timeout=≤60s, env=os.environ.copy())` (`runner.py:54-61`) → parse stdout for counts → classify |
| **Selected approach** | Repository-native runner via a strict allow-list. **PROPOSED:** minimal viable isolation now (explicit env allow-list, low-privilege user, repository allow-list, disclosed in the report); hardened Docker per task as the target (`MASTER.md:518-529`) |
| **Alternatives** | Docker sandbox — the target posture; may not fit the window. A gVisor / microVM tier — post-hackathon. Imposing our own test framework — rejected (`MASTER.md:882`) |
| **Dependencies** | `code_intelligence/test_runner/`; the pinned revision (P0.1); the isolation decision (ticket 08) |
| **Output** | `TestRun` (`models.py:207-220`) — `command`, `commit_sha` (**currently `""`**), `outcome` (`TestOutcome`), `exit_code`, `passed`, `failed`, `skipped`, `duration_ms`, `stdout`, `stderr`, `error`, `started_at`, `finished_at` |
| **Expected behaviour** | Normal → a `TestRun` with a real exit code and captured output. Timeout → `INCONCLUSIVE` with `error` naming the timeout. Command rejected by the allow-list → `INCONCLUSIVE` with the rejection reason. **Missing dependency or collection error → must not be `FAILED`** (currently it is) |
| **Acceptance criteria** | (a) `commit_sha` equals the pinned revision, never `""`; (b) the run record contains the exact command, the SHA, the exit code and the captured output; (c) `outcome == PASSED` iff the exit code is 0 **and** the runner actually observed a test result; (d) a timeout and a missing dependency produce `INCONCLUSIVE`, not `FAILED`; (e) the report names the isolation posture that was used |
| **Verification** | `code_intelligence/tests/test_runner.py`, `test_allowlist.py`; V11 |
| **Evidence** | `code_intelligence/test_runner/runner.py`; `docs/wayfinder/research/code-intelligence-audit.md` |
| **Priority** | **P0.7** (isolation or disclosure), **P1.1** (classification), **P1.2** (widen the command) |
| **Risks / limitations** | The repository's working tree may differ from the pinned SHA (V18) — until P0.1, a `PASSED` describes an unknown tree |
| **Owner / handoff** | Code intelligence, with the isolation decision from ticket 08 |

### 10.5 Stage 5 — Verification (the verdict)

| Field | Content |
|---|---|
| **Capability** | Turn validated run records into a deterministic verdict under a declared, versioned policy |
| **Purpose** | The product's credibility rests on the verdict being computed, not generated |
| **Starting status** | **Failing.** `verification_status` is `record.verification_status or NEEDS_REVIEW` (`investigation_service.py:758`); the column is written `None` once at creation (`:196`) and never again. `VERIFIED` and `NOT_VERIFIED` are unreachable. **There is no verification function.** |
| **Input** | Validated `TestRun` records; the pinned SHA; the retrieved evidence set; the policy snapshot |
| **Validation** | Every input must be a validated record. A stage that did not run may not be treated as a negative result |
| **Processing** | **PROPOSED:** a pure function `decide(facts, policy) -> VerificationStatus + reasons`, evaluated over: did a test run at the pinned SHA; did it complete; did it pass; is there a historical match; is the evidence sufficient. No model call. The result and the policy snapshot are persisted |
| **Selected approach** | A pure, unit-testable Python function over state — exactly as `MASTER.md:329` describes ("the `verify` node is pure Python over state, so it is unit-testable with no LLM call"), implemented without requiring LangGraph |
| **Alternatives** | Let the model decide — **rejected** (`MASTER.md:885`, D10). Leaving it always `NEEDS_REVIEW` — **rejected**: it is not a verdict |
| **Dependencies** | Stage 4's run records; the pinned SHA (P0.1); a versioned policy artefact |
| **Output** | `verification_status` ∈ `VERIFIED` / `NOT_VERIFIED` / `NEEDS_REVIEW` (and `BLOCKED` for the execution state) + the reasons; `policy_version` naming the policy snapshot |
| **Expected behaviour** | Test ran at the pinned SHA and passed → `VERIFIED`. Test ran and failed → `NOT_VERIFIED`. Test did not run, or timed out, or the store was unavailable → `NEEDS_REVIEW` or `BLOCKED` with a stated reason. **Never a model-derived verdict** |
| **Acceptance criteria** | (a) The verdict is a pure function of its inputs — a unit test with a frozen input set produces a frozen verdict, with no LLM in the call path; (b) `VERIFIED` is reachable and means *a test ran at the pinned SHA and passed*; (c) an investigation whose test stage was `SKIPPED` can never be `VERIFIED`; (d) `policy_version` names a policy artefact that exists and is versioned; (e) the report states the reason for the verdict |
| **Verification** | New unit tests over the pure function; a regression test that no LLM client is invoked on the verify path (assert via a spy/fake); an end-to-end case where the verdict flips when the test run flips |
| **Evidence** | `backend/app/services/investigation_service.py:754-758`; `shared/enums/status.py:43-46` |
| **Priority** | **P0.4** |
| **Risks / limitations** | Defining "verified" for a *diagnosis* product is genuinely hard — a green suite does not prove a fix (`BugLens_Complete_Project_Context.md:290-291`). The policy must state what it does and does not assert |
| **Owner / handoff** | Backend, with the policy wording approved by the project owner |

### 10.6 Stage 6 — Optional fix assistance

**Status: out of the next slice unless ticket 09 decides otherwise.** No `PatchAgent` protocol,
implementation, adapter or workspace-isolation code exists; `openhands_sdk` is not installed; the
project runs Python 3.11.7 and OpenHands requires ≥3.12; `smolagents` is not installed either.

The seam that must exist either way (`TECHNICAL_ARCHITECTURE.md:5.1`):

```python
class PatchAgent(Protocol):
    def generate_patch(bug_statement: str, context_pack: ContextPack, workspace_path: str) -> PatchResult: ...
```

**Constraints that hold regardless of the decision** (`MASTER.md:750-752`,
`TECHNICAL_ARCHITECTURE.md:346-351`): the agent **receives** a workspace path, a bug statement and
the cited context; it **returns** a diff. It **never** runs tests, **never** touches Jira, **never**
commits, pushes or merges. Its output is a candidate patch subject to human review, and the
orchestrator validates it by re-running the repository's own suite.

**Output if it is built:** a fix plan, a candidate diff, the validation run records, unresolved
risks, and the approval status. **Never** an unreviewed production change.

### 10.7 Stage 7 — Final report

| Field | Content |
|---|---|
| **Capability** | Assemble the user- and agent-facing report |
| **Purpose** | The deliverable a reviewer reads |
| **Starting status** | **Implemented and verified** (V11), with three defects: `verification_status` always `NEEDS_REVIEW`; `commit_sha` always `null`; `unknowns` not reconciled with results |
| **Input** | The investigation, its plan, the run records, the retrieval diagnostics, the graphify metadata |
| **Validation** | Every factual string must be traceable to a record; model-authored prose must be labelled as model-authored |
| **Processing** | `backend/app/services/investigation_service.py` assembles the report; the frontend renders it and labels the reasoning source (`frontend/src/lib/reportAggregation.ts:130-176`) |
| **Selected approach** | Keep the current shape — it is good — and close the three defects |
| **Alternatives** | A free-text LLM report — **rejected**: it is exactly the failure mode the product exists to avoid |
| **Dependencies** | Stages 2–6 |
| **Output** | `ReportResponse` (`models.py:306-323`) — `investigation_id`, `bug`, `commit_sha`, `test_outcome`, `verification_status`, `review_decision`, `facts[]`, `hypotheses[]`, `unknowns[]`, `history_matches[]`, `code_locations[]`, `test_runs[]`, `limitations[]`, `retrieval` (`RetrievalDiagnostics`), `policy_version`, `llm_calls[]`, `generated_at` |
| **Expected behaviour** | Normal → facts backed by records, hypotheses labelled `PROPOSED` with `confidence`, unknowns that are genuinely still unknown, and a limitations entry for every stage that did not run. Insufficient evidence → `NEEDS_REVIEW` and a list of what is missing. The report **never** claims a verification the run records do not support |
| **Acceptance criteria** | (a) Every `facts[]` entry is either model-authored-and-labelled or derived from a record; (b) no `unknowns[]` entry is contradicted by a completed stage (V11 fails this today); (c) `limitations[]` names every stage that did not run and why; (d) `commit_sha` is the pinned SHA; (e) `verification_status` is the deterministic verdict with a reason |
| **Verification** | `backend/tests/test_investigations.py`, `test_evidence_wiring.py`; `frontend/src/tests/ReportPage.test.tsx` (10 tests); V11 |
| **Evidence** | `shared/api_contracts/models.py:306-323`; V11 |
| **Priority** | Existing; the three defects are **P0.1**, **P0.4**, **P1.5** |
| **Risks / limitations** | `facts[]` are free-form strings, so a model can still state a non-existent `file:line`; **enforcement of the citation contract is P0.4-adjacent and not yet scheduled** |
| **Owner / handoff** | Backend + frontend |

---

## 11. Test execution, deterministic verification, coverage and regression-test strategy

### 11.1 What the repository's own test runner means here

`MASTER.md:746` and `:879` are unambiguous: the repository's own runner is the only producer of
pass/fail, and the LLM is never the final judge. That is honoured today for `test_outcome`.

The gap is **breadth and isolation**, not principle:

- Today exactly one file is executed: `pytest tests/test_blueprints.py -q`
  (`backend/app/services/investigation_service.py:370`, `code_intelligence/test_runner/runner.py:49`).
- The target is the repository's own suite, with the command chosen from repository evidence
  (`pyproject.toml`, `pytest.ini`, `tox.ini`, `Makefile`, CI config) — never from the model and
  never hard-coded.
- `MASTER.md:779-783` describes a five-layer harness: existing tests · build/typecheck ·
  agent-generated tests (lower trust) · coverage · frozen evaluation. **Only layer 1 and a partial
  layer 5 exist.**

### 11.2 The run record — required fields

A run record is auditable only if it answers: *what ran, where, against what, and what came back.*

| Field | Required | Today |
|---|---|---|
| Exact command | yes | ✅ |
| Repository identity and path | yes | ⚠️ path only, in the command's cwd |
| **Commit SHA** | yes | ❌ `""` (`models.py:209` is a required `str`; `investigation_repository.py:428` writes `""`) |
| Start / finish timestamps | yes | ✅ |
| Duration | yes | ✅ |
| Exit code | yes | ✅ |
| stdout / stderr | yes | ✅ |
| Test counts (passed / failed / skipped) | yes | ✅ |
| Timeout flag | yes | ⚠️ implied by `outcome=INCONCLUSIVE`, not a separate field |
| Coverage data | where available | ❌ not collected |
| Isolation posture used | **PROPOSED** | ❌ absent — this is what makes P0.7 auditable |

### 11.3 Failure classification — the required model

Today: exit 0 → `PASSED`; every other non-zero exit → `FAILED`; allow-list rejection and timeout →
`INCONCLUSIVE` (`runner.py:42-46,65-72`).

**Required** (`MASTER.md` §13 statuses; `BugLens_Complete_Project_Context.md:293-295`):

| Condition | Outcome | Note |
|---|---|---|
| Exit 0, tests observed | `PASSED` | the only path to `PASSED` |
| Exit 1, tests observed, ≥1 failure | `FAILED` | a real test failure |
| Exit 2 (collection/interrupted), exit 5 (no tests collected) | `INCONCLUSIVE` | **not a test failure** |
| Timeout | `INCONCLUSIVE` | with the timeout value recorded |
| Missing dependency / import error | `INCONCLUSIVE` | with the error captured |
| Command rejected by the allow-list | `INCONCLUSIVE` | with the rejection reason |
| Sandbox/isolation failure | `BLOCKED` | a distinct execution state, not a test result |
| Repository unavailable / not allow-listed | `BLOCKED` | |

**The invariant that must be enforced and tested: a test that did not run cannot be reported as
passing, and a run that failed to start cannot be reported as failing.**

### 11.4 Deterministic verification policy — required shape

```
verify(facts: VerifiedFacts, policy: PolicySnapshot) -> (VerificationStatus, list[Reason])
```

- Pure function. No model call. Unit-testable with a frozen input set.
- `VerifiedFacts` — validated records only: did a run occur; at which SHA; with which outcome;
  which stages completed; was retrieval performed; is a historical match present.
- `PolicySnapshot` — versioned, persisted with the investigation, and quoted in the report.
  Today `policy_version` is the hard-coded string `"v1"` (`models.py:321`) with thresholds living in
  configuration and no snapshot. **PROPOSED:** a persisted snapshot capturing the thresholds and
  the decision rules that produced the verdict, so a verdict can be re-derived later.
- `VerificationStatus` — `VERIFIED` / `NOT_VERIFIED` / `NEEDS_REVIEW` (`models.py:43-46`), plus
  `BLOCKED` for the execution state.

### 11.4a The test-integrity guard — what makes `VERIFIED` falsifiable

> **Added 2026-10-21** after the project's own minimum-convincing-demonstration specification
> showed that a deleted, skipped or edited test still yields a green suite. Full contract:
> `docs/PHASE2_PM_DECISIONS.md` §5.3.

**The problem.** `pytest` exits 0 when the target test is deleted, when it is skipped, and when it
is edited to always pass. A verdict derived from the exit code alone therefore cannot distinguish
*"the fix works"* from *"the proof was removed"*. Since `MASTER.md`'s whole promise is that the
verdict is **earned**, the verdict must be bound to **a specific test, at a specific revision, that
actually ran and actually passed**.

**The contract.** The run record must carry, in addition to the fields in §11.2:

| Field | Meaning | Source |
|---|---|---|
| `target_test_node_ids` | the pinned test node ids (e.g. `tests/test_blueprints.py::TestNestedBlueprintPrefix::test_child_inherits_parent_prefix`) | chosen at intake, recorded on the investigation |
| `test_file_hashes` | the content hash of each target test file **at the baseline revision** | computed by the runner |
| `baseline_outcomes` | the per-test outcome table from the baseline run | the runner's own report format (JUnit XML for pytest) |
| `candidate_outcomes` | the per-test outcome table from the candidate run | likewise |
| `test_modified` | `candidate test-file hash != baseline test-file hash` | computed |
| `test_executed` | every pinned target node id appears in the candidate's outcome table with status `passed` | computed |
| `test_not_skipped` | no pinned target node id has status `skipped` or `missing` | computed |
| `suite_not_shrunk` | the candidate's total collected test count is **not lower** than the baseline's | computed |

**The rule.**

> `VERIFIED` requires **all** of: a test ran at the pinned revision · the target test executed and
> passed · the target test was not skipped, removed or modified since the baseline · the suite did
> not shrink · the same declared command and the same policy snapshot were used. **Any** failure of
> these conditions yields `NEEDS_REVIEW` with a named reason, and the report must say exactly which
> condition failed.

**The acceptance demonstration.** This is the phase's central test, and it is a *runnable* sequence,
not a claim:

| Sub-step | Action | Required behaviour |
|---|---|---|
| a | Run the target test at the **fixed** revision | `PASSED`; verdict `VERIFIED`; the report names the test node id, the revision, the command and the exit code |
| b | Run the target test at the **buggy** revision | `FAILED`; verdict `NOT_VERIFIED`; the report shows the captured assertion output |
| c | **Delete** the target test, keep the fix, re-run | the suite still exits 0 — but the target test **did not run**. Verdict must be `NEEDS_REVIEW`: *"the target test did not execute"* |
| d | **Skip** the target test | `NEEDS_REVIEW`: *"the target test was skipped"* |
| e | **Modify** the target test to always pass | the test runs and passes, but its content hash differs from the pinned baseline. Verdict must be `NEEDS_REVIEW`: *"the target test was modified since the baseline revision"* |

**Verified fixture state (2026-10-21).** The baseline revision already behaves correctly:
`git -C sample_repo checkout-index -a -f --prefix=…` of `82d6feb` then
`pytest tests/test_blueprints.py` → **2 FAILED** — `AssertionError: Expected /shop/items, got None`
and `AssertionError: Route /api/users not found in []`. The **fixed** revision does **not** exist yet:
the 3-line fix is an uncommitted working-tree diff to `src/tinyroute/blueprints.py`. Committing it
is a Phase 2 deliverable.

### 11.5 What `VERIFIED` must and must not mean — required shape

> `VERIFIED` means: *a permitted test command executed against the pinned revision and returned a
> passing result.* It does **not** mean the root cause was proven, that the fix is complete, or that
> the defect cannot recur. A green suite is evidence about the suite, not about the system.

### 11.5 Coverage — status and prerequisites

**Coverage is entirely absent**: no dependency, no code path, no `coverage_map` table, no
`.coverage` artefact. `MASTER.md:882` calls it "the first Plane-B build item — it is an input, not
a feature"; `:791` calls missing-test detection the flagship capability.

**Prerequisite chain (nothing here is a decision, it is an order):**

```
P0.1 pinned revision  →  P1.7 repository history  →  P2.1 coverage instrumentation
                       →  P2.2 missing-test detection (none/partial/covered)
                       →  P2.3 coverage-guided generation
```

The required shape is already specified: `coverage_map` keyed by `run_id` so coverage history
accumulates (`MASTER.md:577-582`, `TECHNICAL_ARCHITECTURE.md:386-394`), with the repo-native tool's
XML/JSON normalised into it (`MASTER.md:702`).

**The classification** the architecture intends — `none` / `partial` / `covered`
(`MASTER.md:791`, `TECHNICAL_ARCHITECTURE.md:404-411`) — is a function of three facts: did the fix
commit touch a test file; does that test cover the changed lines; is there a baseline to compare
against. **Two of the three are unavailable today** (no history, no coverage), which is why this is
P2 and not P1.

### 11.6 Regression-test strategy for BugLens itself

| Level | Mechanism | Today |
|---|---|---|
| Backend unit + integration | `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q` | ✅ 212 tests, 5 skipped |
| Postgres-backed | same run with a live `DATABASE_URL` | ❌ the 5 skipped tests |
| Lint | `ruff check .` | ❌ 102 errors |
| Frontend build | `npm run build` | ✅ |
| Frontend unit | `npx vitest run` | ✅ 69 tests |
| Frontend E2E | Playwright | ❌ not installed; recorded artefacts invalid |
| CI | — | ❌ none |
| Demo regression | a frozen submission producing a frozen expected report | ❌ absent — see ticket 10 |
| Evaluation | `scripts/evaluate_retrieval.py` | ⚠️ present but the metric is wrong and the corpus is absent |

**The demo regression check is a required P0.5 artefact**: one frozen bug submission, one frozen
repository revision, one expected deterministic output (stage statuses, `test_outcome`, code
locations, verdict). Any change that alters it is visible.

---

## 12. Repository indexing, advanced code-analysis, ranking and change-impact strategy

### 12.1 What exists

| Capability | Implementation | Verified |
|---|---|---|
| File / class / function graph | `code_intelligence/graph/builder.py:73`, Python `ast` | ✅ `code_intelligence/tests/test_graph_builder.py` |
| Deterministic localisation | `code_intelligence/symbols/localize.py:192-195`, weighted term overlap | ✅ V11 — 5 locations with real line ranges |
| Graphify AST graph + HTML renderer | `code_intelligence/graph/graphify_adapter.py` | ✅ V12/V13 — 19 files, 118 symbols, 184 edges |
| Evidence extraction | `code_intelligence/evidence/extract.py` | ⚠️ dead code — called only by its own test |

### 12.2 What is missing, and what it would take

| Gap | Consequence | Shortest reliable path | Priority |
|---|---|---|---|
| **tree-sitter** | Python-`ast` only — no other language, no byte offsets, no `test` node kind | Add `tree-sitter` + `tree-sitter-language-pack`; keep the `ast` path as the fallback so the fixture never regresses | P2.5 (P1.4 enabler) |
| **Parse-error fallback** | A file with a syntax error is silently skipped and counted | Reuse the sliding-window/line-window fallback pattern from the architecture (`MASTER.md:655`, `:697`) — the chunker in `retrieval/indexing/chunker.py` is the wrong shape for code | P1.4 |
| **Persisted index** | The graph is recomputed every run; results are not addressable afterwards | Add `code_nodes` with `UNIQUE(repo, kind, key)` and `graph_version` = SHA (`MASTER.md:559-576`) | P1.4 / P1.3 |
| **Personalised PageRank** | Ranking is term-overlap only | Needs the persisted dependency graph first; then ~150 lines of `networkx` personalised PageRank blended with the semantic score (`MASTER.md:700`) | P2.4 — and `MASTER.md:896` requires demonstrated value before it earns its place |
| **Structural chunking** | No code chunking exists at all | Implement alongside the index: structural chunks where the parse succeeds, sliding-window fallback on `ERROR` nodes (`MASTER.md:655`) | P2.5 |
| **Blast radius / change-impact** | Not implemented | Reverse traversal over `code_edges` — the recursive SQL is already specified at `TECHNICAL_ARCHITECTURE.md:247-263` | **P0 (Phase 2)** — P1.3 prerequisite |
| **Git history** | `sample_repo` has one commit; `inputs/history/` is empty | Restore the fixture's history so `commit modifies file` edges exist (`MASTER.md:405`) | P1.7 |

### 12.3 The three analyses that must stay distinct

`TECHNICAL_ARCHITECTURE.md:198-206` draws this distinction and it must survive into the next phase:

- **T1 — blast radius**: what is structurally downstream of a change.
- **T2 — test-failure prediction**: which tests will break. Google's measurement that proximity is
  *anti-correlated* with breakage applies here.
- **T3 — culprit identification**: which commit broke a failing build.

Mixing them is how a system ends up claiming that proximity justifies test selection — explicitly
rejected (`MASTER.md:795`, `:882`).

### 12.4 What code-analysis results must carry

Every location returned to a user or a downstream agent, per the brief and `MASTER.md:441-443`:

| Field | Today | Required |
|---|---|---|
| Repository identity | ✖ | the repository name/path |
| **Commit SHA** | ✖ | the pinned revision the result was computed against |
| File path | ✅ | unchanged, always under the repository root |
| Line range | ✅ | `start_line`/`end_line` that actually exist at that SHA |
| Symbol identity | ✅ | unchanged |
| **Evidence identifier** | ✖ | an `evidence_id` that resolves to the record that justifies the location |
| Relationship provenance | ✖ | for edges: `source`, `observed_at`, `graph_version`, `confidence` |
| **Confidence** | ✖ | where meaningful — and *absent* where it would be a fabricated number |
| Warnings for gaps | partial | unsupported language, incomplete parse, missing edges, unavailable history, stale index — each surfaced, never silent |

### 12.5 Explicit warnings the system must always emit

- The index is stale relative to the pinned SHA.
- The file could not be parsed and was skipped (with the count).
- The language is unsupported by the analyser.
- The repository has no usable history, so no `commit modifies file` edges exist.
- The analysed working tree differs from the pinned revision.
- Graphify was unavailable or failed — and, if so, which renderer produced the page
  (`origin: graphify-labs` vs `buglens` vs `unknown`, `shared/api_contracts/models.py:331-357`).

---

## 13. Historical retrieval, provenance, evidence-pack and citation requirements

### 13.1 The context pack

`MASTER.md:20` and `:103` describe a **context pack**: a cited, versioned artefact carrying the
retrieved evidence identifiers, historical matches, repository/code references, relevant tests,
hypotheses, missing information and provenance, handed to the UI, the MCP server and the agent.

**Status: Missing.** No context-pack entity exists. Today the "pack" is the assembled
`ReportResponse` — which is a *rendering*, not a versioned, citable artefact.

**The contract that must exist:**

| Component | Requirement |
|---|---|
| **Identifiers** | Emitted by the retrieval harness — the document the harness retrieved. Never authored by a model (`MASTER.md:74-75`, D12) |
| **Provenance** | `source_url`, `source_type`, `external_id`, `score`, `snippet`, `synthetic` — already on `HistoryMatch` (`models.py:143-169`) |
| **Code references** | file + symbol + lines + SHA + `evidence_id` |
| **Run records** | command, SHA, exit code, output, timestamps |
| **Policy snapshot** | the versioned policy that produced each decision |
| **Missing information** | what was looked for and not found, and why |

### 13.2 The citation contract — not enforced today

`MASTER.md:598-616` states the two-part contract: the retrieval harness emits the identifier of
the document *it* retrieved, and the LLM never authors an identifier — it selects from what it was
given. `MASTER.md:612` notes this is a generation-contract change, not a prompt tweak, and cites
prompted-citation precision of 2.0–19.8%.

**Verified state:** `backend/app/services/evidence_service.py` performs no citation validation.
`facts`, `hypotheses` and `unknowns` are free-form `list[str]`
(`shared/api_contracts/models.py:199-204`), so on the LLM path a model can state a
`file:line` that does not exist, and it is persisted and displayed as a "fact".

**Required:** every `file:line` or record identifier appearing in `facts[]` must be checked against
the set of identifiers the harness supplied. An unchecked identifier is either removed or moved to
`unknowns[]` with the reason *"identifier not present in the retrieved evidence"*.

**This is a contract change.** It touches `shared/api_contracts/`, which per `AGENTS.md` requires a
matching update to `docs/api/API_CONTRACTS.md` in the same pull request.

### 13.3 Historical evidence and the current-code investigation

`docs/workflows/investigation_workflow.md:27-35` defines the three supported scenarios, and they map
onto the brief's acceptance cases:

| Case | Required behaviour | Current state |
|---|---|---|
| **A — match found** | Ranked matches; their `affected_files` seed localisation as **hints**; the report distinguishes historical evidence from current-code evidence | **Blocked by the corpus/repository domain mismatch** (V23): a match can never point at a file that exists in the analysed repository |
| **B — no match** | `history_matches == []` is a valid, honest result; the workflow continues from repository analysis only; "no historical match found" is recorded as a limitation | ✅ works — but only because retrieval is disabled; the *distinction* between "no match" and "did not run" is broken (P0.3) |
| **C — insufficient evidence** | Nothing above threshold and no test reproduced → `NEEDS_REVIEW` / insufficient evidence; the report lists what is missing; **the system never invents a cause** | ⚠️ partially — `NEEDS_REVIEW` is always the answer (P0.4), and the limitation list does enumerate the gaps |

### 13.4 Rules that must hold

1. **A similar issue is not proof of an identical cause.** `MASTER.md:98` and
   `docs/architecture/system_architecture.md:441-444`: historical matches are supporting context.
2. **Absence of a historical match must not end the current-code investigation** (scenario B).
3. **Absence of an edge is not evidence of absence** (`MASTER.md:443-444`).
4. **Synthetic data must be labelled as synthetic** — `synthetic: true` on every match, and the
   UI tag. This is already the convention (`AGENTS.md`, `models.py:158`).
5. **Retrieved identifiers must be validated by application code, not invented by an LLM**
   (`MASTER.md:665-676`).

---

## 14. Optional patch workflow, sandbox requirements and human approval boundaries

### 14.1 The four approval boundaries (unchanged, and binding)

`MASTER.md:629-634`, `:839-859`, `TECHNICAL_ARCHITECTURE.md:616-621`:

1. **Jira write-back** — a comment only. Never a field mutation, never an auto-close.
2. **Creating test files in the target repository.**
3. **Creating a patch or a draft PR.**
4. **Any merge** — and BugLens never merges.

Additionally: **autonomous merge and deployment are permanently out of scope** (`MASTER.md:856`).

**Status:** structurally declared in `MASTER.md` and echoed in
`docs/workflows/investigation_workflow.md:42`, but the `review_decisions` table is never written by
any application code and the report's `review_decision` is always `PENDING` (V11). **The gate is
declared but not implemented** — P1.6.

### 14.2 The sandbox requirement

`MASTER.md:198-213` and `:516-534` state the target posture precisely. The **single most important
property** is that long-lived credentials live in the orchestrator and never in the sandbox; the
LLM is called from the orchestrator so sandboxed code cannot reach the key.

**Verified state: this property is currently violated.** `env=os.environ.copy()`
(`code_intelligence/test_runner/runner.py:54-61`) hands the analysed repository's code every secret
the orchestrator holds, and the analysed code runs as root inside the backend container.
`docker/sandbox.Dockerfile` — the artefact the design expects — **does not exist**, while
`docker-compose.yml:16-17` describes an isolated sandbox.

**Required minimum for the next delivery (PROPOSED, pending ticket 08):**

| Control | Minimum viable | Target |
|---|---|---|
| Repository allow-list | the pinned sample repository only; a caller-supplied path is rejected | unchanged |
| Environment | an explicit allow-list (`PATH`, `HOME`, `PYTHONPATH`, `LANG`, …) — **not** `os.environ.copy()` | unchanged |
| Credentials | none of the orchestrator's keys reach the child | unchanged |
| User | a non-root, non-service account | `--user 65534:65534` |
| Network | disabled where the runner permits it | internal network + egress-proxy allowlist |
| Resources | CPU / memory / PID limits | `--memory=4g --memory-swap=4g --cpus=2 --pids-limit=512` |
| Filesystem | a disposable copy; the host checkout is never mutated | read-only base + overlay upperdir, tmpfs `/tmp` |
| Lifetime | host-side wall-clock kill; one container per task, never reused after a timeout | unchanged |
| Audit | a `sandbox_runs`-style row per execution | `MASTER.md:583-590` |
| **Disclosure** | the report must name the posture that was actually used | **required even if the target is deferred** |

### 14.3 If patch generation is in scope

The following must exist before a candidate diff is produced:

1. A `PatchAgent` implementation behind the protocol (`TECHNICAL_ARCHITECTURE.md:283-292`).
2. A **workspace the patch agent cannot escape** — it receives a path and must not be able to reach
   the orchestrator's credentials, the network, or Jira.
3. **Enforcement that it never runs tests** — the orchestrator runs them, deterministically, and
   feeds the verdict back. This is a *capability* restriction, not a prompt instruction.
4. **A human approval gate** before the patch is applied, committed, pushed, or turned into a PR.
5. **Validation by re-running the same declared suite** against the patched tree, with the
   fail-before / pass-after comparison recorded (`MASTER.md:796`).

**Fallback if the SDK cannot be installed or the sandbox cannot be built:** implement the protocol
with a deterministic stub that returns "not available" with a reason, so the seam and the gate are
exercised and the report honestly says the patch agent did not run. **Never** silently substitute a
weaker agent and present it as the approved one.

---

## 15. Data model and API requirements

### 15.1 Existing structures (verified)

**12 tables** in `database/schema.sql` plus 5 migrations
(`0001_baseline` → `0005_investigation_plan_llm_calls`; `0002` creates `investigation_plans` and
`0003` creates `document_chunks`). A 13th `CREATE TABLE` string in `schema.sql` is a comment
(`schema.sql:281`) and creates nothing. The application's live tables, per the backend-audit and
retrieval-audit:

| Table | Used | Notes |
|---|---|---|
| `investigations` | ✅ | the investigation row; `verification_status` written once and never updated |
| `bug_reports` | ✅ | the intake payload; `created_at` written but never read |
| `investigation_plans` | ✅ | `facts` / `hypotheses` / `unknowns` / `source` / `llm_calls` (migration `0005`) |
| `investigation_steps` | ✅ | per-stage status, summary, timestamps, error |
| `code_evidence` | ✅ | `file_path`, `symbol`, `start_line`, `end_line`, `reason`; **`commit_sha` hard-coded `""`** |
| `test_runs` | ✅ | command, outcome, exit code, counts, stdout/stderr, timestamps; **`commit_sha` `""`** |
| `source_references` | ✅ | the citations for a retrieval result; `external_id` never written by the backend |
| `indexed_documents` | ✅ | the retrieval corpus |
| `document_chunks` | ✅ | chunked documents |
| `webhook_events` | ✅ | stored; **`processed` never set** — events are never processed |
| `embedding_runs` | ✅ | one row per re-embedding / ingestion batch (`retrieval/db.py:293,315`; `retrieval/embeddings/reindex.py:18`) |
| `investigation_hypotheses` | ❌ | **declared, never touched** — hypotheses live in `investigation_plans.hypotheses` jsonb |
| `review_decisions` | ❌ | **declared, never touched** — the review queue has no write path |

**Also missing relative to the architecture:** `code_nodes`, `code_edges`, `coverage_map`,
`sandbox_runs` (`MASTER.md:559-590`), and `issue_edges` (`MASTER.md:545-556`) — the whole Plane-A
edge table is absent, consistent with the Plane-A capabilities being absent.

**Two schema hygiene items:** `investigations.run_error` stores a JSON *limitations array* — a
column/semantic mismatch. `indexed_documents.synthetic` is seeded as the **string** `"true"` in
`seed_documents_full.json` rather than a boolean.

### 15.2 Proposed structures

Each requires a migration and a `docs/database/DATABASE_DESIGN.md` update per `AGENTS.md`.

| Table | Purpose | Priority |
|---|---|---|
| `code_nodes` | `UNIQUE(repo, kind, key)` + `loc` jsonb + `graph_version` — the duplicate-node guard (`MASTER.md:559-576`) | P1.3 / P1.4 |
| `code_edges` | `src_id`, `dst_id`, `edge_type`, `source`, `graph_version`, `observed_at`, `confidence`, `evidence_id` — provenance on every edge | P1.3 |
| `sandbox_runs` | `run_id`, `task_id`, `repo`, `repo_sha`, `image`, `cmd`, `exit_code`, `timed_out`, `stdout_tail`, `coverage_delta`, timestamps — the audit trail of what actually ran (`MASTER.md:583-590`) | P0.7 (minimal) / P1.3 (full) |
| `policy_snapshots` | the versioned policy that produced a verdict, referenced by `policy_version` | P0.4 |
| `coverage_map` | keyed by `run_id` so coverage history accumulates (`MASTER.md:577-582`) | P2.1 |

**Migration discipline** (from `AGENTS.md`): a new table or column requires the migration *and* a
`docs/database/DATABASE_DESIGN.md` update *and* a team notice, in the same pull request.

### 15.3 API requirements

**Existing surface — 10 operations, verified from `openapi.json` (V16):**

| Method | Path |
|---|---|
| GET | `/api/v1/health` |
| POST | `/api/v1/investigations` |
| GET | `/api/v1/investigations/{investigation_id}` |
| GET | `/api/v1/investigations/{investigation_id}/report` |
| GET | `/api/v1/investigations/{investigation_id}/graphify` |
| GET | `/api/v1/investigations/{investigation_id}/graphify/meta` |
| GET | `/api/v1/investigations/{investigation_id}/graphify/report` |
| GET | `/api/v1/metrics` |
| POST | `/api/v1/search` |
| POST | `/api/v1/webhooks/{provider}` |
| GET | `/health` (root; `include_in_schema=False`) |

**Contract defects to fix:**

1. `docs/api/API_CONTRACTS.md` documents `GET .../graphify/meta` (§8c, line 482) and
   `GET .../graphify/report` (§8d, line 539) but **omits `GET .../graphify`** — the HTML endpoint the
   report iframe actually loads — and omits `GET /health`. Its §3/§5 describe planning as
   synchronous; its §3 field table omits `sources`; its §8c/§8d claim 404 `VALIDATION_ERROR` where
   the code raises `NOT_FOUND`; and its documented 422 `UNPROCESSABLE_ENTITY` is never raised.
2. `SearchResponse` has no `ok` field while `RetrievalDiagnostics` does — the two shapes disagree
   about whether a search succeeded.
3. `TestRun.commit_sha` is a **required** `str` populated with `""`. A required field that means
   "unknown" is empty string is a contract bug. **PROPOSED:** make it `str | None`, or guarantee it
   is populated.
4. `CodeLocation` has no `commit_sha`, `evidence_id` or `confidence` — required by §12.4.
5. `RetrievalDiagnostics.ok` defaults to `True` — should default to `False` or be required
   alongside a non-empty `failures`.

**Proposed additions (P0/P1 only):**

| Endpoint | Purpose | Priority |
|---|---|---|
| `GET /api/v1/investigations` | a real list endpoint — today the list is `localStorage`-only (`frontend/src/pages/InvestigationsListPage.tsx:25`) | P1.6 |
| `POST /api/v1/investigations/{id}/review` | the review-queue write path against the declared `review_decisions` table | P1.6 |
| `GET /api/v1/evaluation/{run_id}` | the frozen evaluation result, callable against a frozen policy + corpus (`MASTER.md:887`) | P0.5 |
| `GET /api/v1/repositories` | a real repositories endpoint, replacing the `localStorage` store | P2 |

**Conventions to preserve:** the shared error envelope `{ "error": { "code", "message", "details" } }`
for every non-2xx (`AGENTS.md`, `shared/api_contracts/models.py:393-405`); 400 (not 422) for
validation errors (`backend/app/main.py:62-69`); `null` = not yet available and `[]` = empty
collection, never `null` (`AGENTS.md`).

---

## 16. Workstreams and dependency-ordered implementation slices

Slices are ordered by dependency, not by calendar. Each names its prerequisite, the files it
touches, and the evidence that closes it.

### Slice 0 — Truth (documentation + hygiene) · *no dependencies* · P0.8

**Why first.** The next agent's first act is to read `MASTER.md`, which says nothing is built
(C1). Fixing that costs an hour and prevents the entire team repeating this audit.

- Update the status headers of `docs/MASTER.md`, `docs/TECHNICAL_ARCHITECTURE.md`,
  `docs/architecture/system_architecture.md`, `docs/workflows/investigation_workflow.md`.
- Update `AGENTS.md` and `retrieval/README.md` to cite ADR-0007 (C11).
- Update `docs/api/API_CONTRACTS.md` against the verified 10-route surface (C13).
- Resolve the `sample_repo/README.md` references to missing fixture files (C15).
- Bring `ruff check` to zero (102 → 0); fix the `B904` in
  `backend/app/services/investigation_service.py:718` and the `E731` in
  `backend/app/services/graphify_render.py:25`.
- Add `.buglens/`, `artifacts/`, `*.png`, `frontend/test-results/`,
  `frontend/vitest-output.txt`, `frontend/playwright_output.txt` to `.gitignore`; remove the
  1 668 stale Graphify output directories; delete the invalid recorded test artefacts so nobody
  cites them.
- Move `move_hist.py` out of the repository root (it is an untracked scratch script with an
  undefined name at line 31).

**Closes when:** `ruff check .` exits 0; the canonical documents' status claims match §3.3; the
working tree has no untracked build output; `git status` is clean except for intentional changes.

### Slice 1 — Pin the revision · *Slice 0* · P0.1

- Resolve the repository SHA server-side at intake and store it on the investigation
  (`InvestigigationSummary.commit_sha` already exists; today it is `null`).
- Make the runner and the evidence carry that SHA. Change `TestRun.commit_sha` handling so it is
  never `""`.
- Make `sample_repo` deterministic: commit the BL-001 fix on a second commit (or reset the working
  tree) so the tree matches the recorded revision, and record the baseline revision.
- Add a check that the working tree matches the pinned SHA, and surface a warning when it does not.

**Files:** `backend/app/services/investigation_service.py`,
`backend/app/repositories/investigation_repository.py`,
`code_intelligence/test_runner/runner.py`, `shared/api_contracts/models.py`, `database/schema.sql`.

**Closes when:** a live run's `TestRun.commit_sha` equals the repository HEAD at run time; the
report's `commit_sha` is non-null; a test asserting a dirty tree produces the warning.

### Slice 2 — Honest retrieval · *Slice 1* · P0.3

- Point the default `.env`/`.env.example` at a working PostgreSQL DSN; make the SQLite default
  either supported or removed (ticket 07).
- Add a distinct `not_run` / `unavailable` state to the retrieval diagnostics; fix
  `RetrievalDiagnostics.ok` so a failed search is not `ok: true`.
- Fix the `retrieve` step summary so it distinguishes "found nothing" from "could not run"
  (`investigation_service.py:86-95` already can — the summary text does not).
- Fix the RRF weight misalignment (`retrieval/hybrid_search/search.py:265-287, 341-352`).
- Ensure the 5 skipped DB tests run and pass with a live database.

**Closes when:** with Postgres up, `pytest retrieval/tests/test_search.py` passes with 0 skips; a
search against an unreachable store returns a state distinguishable from an empty result; the
report's `limitations` names the reason.

### Slice 3 — Corpus ↔ repository alignment · *Slice 2* · P0.2

- Regenerate or extend the seed corpus so `affected_files` name files that **exist** in
  `sample_repo` (the `shop/*` domain → `tinyroute/*`).
- Restore `sample_repo/inputs/history/historical_records.jsonl` and `inputs/source_manifest.json`
  with real records linking the synthetic bugs to the upstream `pallets/flask` issues
  (BL-001 ↔ FLASK-4935 is already documented at `sample_repo/README.md:15`).
- Give the corpus a `related_issue_ids` structure so duplicate/related retrieval has something real
  to find.

**Closes when:** a submitted bug about `register_blueprint` returns a historical match whose
`affected_files` includes a path that exists in `sample_repo` — i.e. **acceptance Case A passes**.

### Slice 4 — A real verdict · *Slice 1* · P0.4

- Write a pure `decide(facts, policy) -> (VerificationStatus, reasons)` in the backend.
- Persist a policy snapshot; record it on the investigation; quote it in the report.
- Make `VERIFIED`, `NOT_VERIFIED` and `BLOCKED` reachable; make the watchdog deadline consistent
  with the Graphify budget.
- Add the citation contract: validate every identifier in `facts[]` against the supplied evidence
  set (a `shared/` contract change → update `docs/api/API_CONTRACTS.md` in the same PR).

**Closes when:** a unit test over a frozen input set yields a frozen verdict with no LLM in the
call path; a passing run yields `VERIFIED`; a skipped test stage can never yield `VERIFIED`.

### Slice 5 — Reproducible cold start · *Slices 0–4* · P0.6

- One documented command sequence from a fresh clone to a running system with seeded data; add it
  to `RUN.md` and `README.md`.
- A `.env.example` that works; unblock `npm ci` by reconciling `package.json` with
  `package-lock.json`.
- Add CI: `.github/workflows/ci.yml` running the backend suite (with Postgres service), `ruff`,
  `npm run build` and `npx vitest run`.
- Add the demo regression check (Slice 6) to CI.

**Closes when:** a fresh clone on a clean machine reaches a working report following only the
documented commands, and CI is green.

### Slice 6 — Dataset-agnostic evaluation harness · *Slices 2, 3* · P0.5

> **Reframed by the 2026-10-20 decision.** The slice now builds the *plumbing* — the adapter
> interface, the normalised-record contract, the frozen-artefact machinery and the fixed metric
> definitions — rather than loading a specific corpus. It is demonstrated against whatever dataset
> is available at the time (including the current synthetic corpus, as a provisional adapter) and
> is ready to accept the real dataset's adapter when it arrives.

- Define the `DatasetAdapter → NormalisedRecord → Metrics` contract (§18.1). The adapter interface
  is the only place a dataset's schema may be known.
- Write the `NormalisedRecord` model, with an open, typed label bag and explicit
  `None` / `UNKNOWN` semantics — never a fabricated default.
- **Fix the metric definitions** in `scripts/evaluate_retrieval.py` — precision is a true
  intersection-over-retrieved ratio, not `len(results)/k` (`:68`). Add F1, a per-configuration
  comparison (vector-only / hybrid / hybrid+rerank), a false-positive rate on unrelated queries,
  and latency.
- Report any metric that cannot be computed as `NOT_APPLICABLE` **with a reason**, never as zero.
- Build the frozen-artefact machinery: the snapshot identity, the normalised corpus, the policy
  snapshot, and the expected-results baseline.
- Implement a **provisional adapter** over the current synthetic seed corpus, and record its
  baseline — labelled as synthetic, as a provisional baseline, not as a capability claim.
- Add the demo regression check: one frozen submission → one expected report.

**Closes when:** `python scripts/evaluate_retrieval.py` runs against a frozen corpus through the
adapter interface, prints precision / recall / F1 with real negatives, reports
`NOT_APPLICABLE` with reasons for anything it cannot compute, and the number is reproducible across
two runs. **Thresholds are proposed targets until the baseline is measured** — see §18.6.

**Deferred to the dataset tickets:** the selection of the real dataset and the derived repository
(tickets 11 and 12), and the licence determination (criterion B1/B8).

### Slice 7 — Isolation · *Slices 1, 4* · P0.7

- Minimum viable: explicit environment allow-list, repository allow-list, low-privilege user where
  feasible, and a **report limitation naming the posture**.
- Target: a hardened Docker container per task (`docker/sandbox.Dockerfile`), with the
  `sandbox_runs` audit row.

**Closes when:** the child process environment contains no orchestrator credential; the report
names the isolation posture used; a timeout and a missing dependency yield `INCONCLUSIVE`, not
`FAILED`.

### Slice 8 — Runner breadth and classification · *Slice 7* · P1.1, P1.2

- Choose the repository's own test command from repository evidence (config files), not a hard-coded
  string.
- Implement the full outcome classification (§11.3).

**Closes when:** the runner executes the repository's declared suite; the classification table in
§11.3 has a test per row.

### Slice 9 — Persisted code graph · *Slices 1, 7* · P1.3, P1.4

- `code_nodes` + `code_edges` with `graph_version` = SHA and `source = observed_graphify`.
- Persist the AST index; add `commit_sha` + `evidence_id` to `CodeLocation`.
- Fill Graphify's git-SHA gap.

**Closes when:** a location resolves to a stored node with a SHA and an `evidence_id`; the edges
carry provenance.

### Slice 10 — Review queue, reconciliation, hardened docs · *Slices 4, 5* · P1.5, P1.6

- The `review_decisions` write path (accept / reject / abstain) and a real list endpoint.
- Reconcile `unknowns` against the completed stages.

**Closes when:** a reviewer can accept or reject a suggestion and the decision is stored; the
report's `unknowns` contain nothing the run has since answered.

### Dependency summary

```
Slice 0 ──► 1 ──► 2 ──► 3 ──► 5 ──► (demo reproducible)
  │        │        │        │
  │        └────────┴────────┴──► 6 (evaluation) ──► 5
  │        └──► 4 (verdict) ──► 5
  │        └──► 7 (isolation) ──► 8 (runner breadth) ──► 9 (code graph) ──► 10
  └──────────────────────────────────────────────────────────────────────────► (P2: coverage chain)
```

**P0 critical path:** `0 → 1 → 2 → 3 → 4 → 5`, with `7` running in parallel from `1`.
The last mile is Slice 5 (reproducibility), so **Slice 0 and Slice 5 must not be cut** — they are
what make the delivery defensible.

---

## 17. Acceptance criteria and reproducible verification commands

### 17.1 The commands that constitute "the system works"

```bash
# Backend (from the repository root, with the virtualenv active)
python -m pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q
# Expected: exit 0, 212 tests, 0 failures, 5 skipped (0 skipped once PostgreSQL is live)

python -m ruff check .
# Expected: exit 0, "All checks passed!"

# Frontend
cd frontend && npm run build          # Expected: exit 0, tsc -b && vite build succeeds
cd frontend && npx vitest run         # Expected: exit 0, 16 files / 69 tests

# Runtime
python -m uvicorn backend.app.main:app --reload
curl -s localhost:8000/api/v1/health
curl -s localhost:8000/api/v1/metrics
```

### 17.2 The end-to-end acceptance scenarios

The seven scenarios below are derived from the brief and from
`docs/workflows/investigation_workflow.md:27-35`. **Each states what can already be executed, what
fails today, and the exact condition that makes it pass.** None of them is marked as passing until
it has been executed.

| Case | Scenario | Executable today | Fails today | Passes when |
|---|---|---|---|---|
| **A** | A historical match is found, the workflow continues, and the report separates historical from current-code evidence | ❌ no match can be produced (V11: 0 matches) — and even if it could, its `affected_files` would point at `shop/*` files that do not exist in `sample_repo` | the corpus/repository domain mismatch (V23); retrieval disabled | Slice 3 lands **and** Postgres is live: a match exists, its `affected_files` name real `sample_repo` paths, and the report labels the match as historical context, not proof |
| **B** | No historical match is found; the system continues with current-code analysis and does not invent a historical link | ⚠️ partially — today it "finds nothing" **because retrieval never ran** | the "did not run" vs "found nothing" conflation (P0.3) | Slice 2 lands: an empty result is reported as empty *with* `retrieval_methods` naming the retrievers that ran, and the workflow continues to localisation and tests |
| **C** | Evidence is insufficient / execution blocked; the system reports the real state and does not claim successful verification | ⚠️ partially — limitations are listed honestly (V11), but the verdict is always `NEEDS_REVIEW` for the wrong reason | `VERIFIED`/`NOT_VERIFIED`/`BLOCKED` unreachable; `unknowns` not reconciled | Slice 4 lands: a blocked or insufficient run yields a distinct status **with a stated reason**, and the report never asserts a verification the records do not support |
| **D** | A permitted existing test command executes against an identified revision; the real result is captured and is reproducible | ⚠️ yes for the result, **no for the identity** — the run is real (exit 0, 2 passed, stdout captured) but `commit_sha` is `""` and the tree is dirty | P0.1 | Slice 1 lands: the run record names the command, the SHA, the exit code and the output, and the same SHA yields the same result twice |
| **E** | A candidate patch is verified against a baseline under the same declared policy; the LLM does not decide pass/fail | ❌ entirely — no `PatchAgent`, no baseline, no comparison | **deferred by decision** — ticket 09 ruled patch generation out of this slice | **Not applicable to this slice.** The case is **deferred, not passed**. The prerequisites are recorded in ticket 09: Python ≥3.12 or a pinned `smolagents`, the Docker sandbox tier, a real buggy/fixed revision pair, and a review-queue write path |
| **F** | Code localisation uses supported repository evidence; locations carry file, symbol, revision and an explanation of uncertainty when indexing is incomplete | ⚠️ partly — file, symbol and line range are real (V11); the revision and the uncertainty do not exist | P0.1 / P1.4 | Slice 1 (+9) lands: every location carries its SHA; every returned line range exists at that SHA; parse gaps are surfaced with counts |
| **G** | Every consequential action respects its approval rule; no autonomous merge or deploy | ⚠️ structurally — the rules are declared everywhere; the write path does not exist | `review_decisions` is never written | Slice 10 lands: a review decision is stored against a suggestion, and no code path can merge or deploy |

### 17.3 P0 exit criteria (observable, reproducible)

| # | Criterion | How it is judged |
|---|---|---|
| E1 | The full backend suite passes with 0 failures and 0 skips when PostgreSQL is available | `pytest … -q` exit 0; the junit XML shows `skipped="0"` |
| E2 | `ruff check .` exits 0 | command exit code |
| E3 | The frontend builds and its tests pass | `npm run build` and `npx vitest run` exit 0 |
| E4 | Every run record names the exact command, the commit SHA, the exit code and the captured output | a live run's `TestRun` has a non-empty `commit_sha` equal to the repository HEAD |
| E5 | The verdict is deterministic, model-free and reaches `VERIFIED` on a passing run | a unit test over a frozen input set; a spy asserts no LLM call on the verify path |
| E6 | A failed or skipped retrieval is distinguishable from an empty retrieval | the API response and the report both state which retrievers ran |
| E7 | A historical match's `affected_files` name files that exist in the analysed repository | an automated assertion over the corpus and the repository tree |
| E8 | `verification_status` is never `NEEDS_REVIEW` merely because it was never computed | the field is always derived from the policy |
| E9 | The demo is reproducible from a clean checkout via the documented commands | a documented cold-start sequence, executed on a clean clone, reaches a report |
| E10 | The canonical documents' status claims match reality | a review of §4.2 shows every row closed |
| E11 | The evaluation harness runs **through the dataset-adapter interface** against a frozen corpus with real negatives, reports `NOT_APPLICABLE` with reasons for anything it cannot compute, and produces reproducible metrics | two consecutive runs over the same frozen snapshot + policy give the same numbers; precision is computed as a true intersection ratio; the metrics code contains no dataset-specific branch |
| E12 | No credential reaches the executed child process | a test asserts the child environment contains no orchestrator secret |
| E13 | The report's `unknowns` contain nothing the run has since answered | an automated check comparing `unknowns` against the completed stages |
| E14 | **The report names the isolation posture that was actually used** | a run's report contains a non-empty isolation-posture string; the wording matches ticket 08's controls |
| E15 | The `retrieve` stage distinguishes "found nothing" from "could not run" | with the store unreachable, the report's `retrieval.failures` is populated, `retrieval.ok` is not `true`, and the step summary does not read *"No historical matches found."* |

---

## 18. Evaluation methodology and available metrics

> **Ratified (2026-10-20): the evaluation strategy is dataset-agnostic. No corpus is selected in
> this phase.** A real-world dataset containing software errors, bug reports, issue tickets, error
> descriptions and related information is being obtained from Kaggle, and a software repository and
> its artefacts will be synthesised or adapted from it. The dataset and the repository may change as
> the data is inspected. What is fixed below is the **strategy**, the **selection criteria** and
> the **gate definitions** — not the corpus.

### 18.1 The harness contract — dataset-agnostic by construction

The evaluation harness must be written against a declared input contract, not against a particular
dataset's schema:

```
DatasetAdapter  ->  NormalisedRecord  ->  Metrics  ->  Report
   (per dataset)     (one fixed shape)   (fixed)     (fixed)
```

- **`NormalisedRecord`** declares the fields every metric may use, with explicit
  `None` / `UNKNOWN` semantics — never a fabricated default. Proposed shape: `record_id`, `title`,
  `description`, `source_uri`, `labels` (an open, typed label bag: `relevance_group`,
  `affected_files`, `affected_symbols`, `fix_commit`, `test_command`, `regression_tests`,
  `severity`, `category`), `raw` (the untouched original record) and `provenance` (dataset id,
  version/digest, row index, licence, retrieval date).
- **All dataset-specific mapping lives in the adapter.** No metric, no threshold and no report code
  may branch on a dataset's identity. A second dataset must be evaluable by adding an adapter, not
  by editing the harness.
- **Metric definitions are dataset-independent and stated once.** Precision is a true
  intersection-over-retrieved ratio — *not* `len(results)/k` as at `scripts/evaluate_retrieval.py:68`.
- **Every metric that cannot be computed on a given dataset is reported as `NOT_APPLICABLE` with a
  reason** — never as zero, never silently omitted.

### 18.2 What exists today, and what it is good for

| Asset | State | Usable as |
|---|---|---|
| `scripts/evaluate_retrieval.py` | present; `mean Prec@k = len(results)/k` (`:68`) — **not precision**; no F1, no per-config comparison, no false-positive rate, no latency | ❌ the metric definition must be fixed; the script becomes the harness's entry point |
| `data/duplicate_pairs.yaml` | 35 pairs, all `label: duplicate`; each query built from the target's own `title + body[:280]` (`scripts/import_external.py:177`) | ❌ self-retrieval with **no negatives** — cannot measure discrimination |
| The corpus it was evaluated against (`data/processed/`, `data/raw/`, `archive (10)/`) | **absent from the repository** | ❌ |
| The recorded `Recall@10 = 1.000` (`data/README.md:64-68`) | 0 of 35 targets exist in the committed seeds | ❌ **not reproducible — must not be cited** |
| `database/seeds/seed_documents_full.json` | 500 synthetic documents | ✅ a **provisional** adapter's input while the real dataset is obtained |
| `database/seeds/seed_documents.json` | 6 documents | ✅ a smoke corpus |
| `buglens_bug_corpus/data/bugs_clean.jsonl` | 72 records / 61 distinct `pallets/flask` issues, with fix SHAs, changed files, changed symbols, regression-test files, real `test_command` strings | ⚠️ a **candidate supplementary fixture** — retained, replaced or dropped per O7/O8; a licence check is required (criterion B1/B8) |
| `buglens_bug_corpus/data/confirmed_relationships.jsonl` | one derived relationship group (`FLASK-4935`, `FLASK-4560`, `FLASK-4230`) | ⚠️ a candidate seed for a related-bug set |
| `sample_repo` | 1 commit, 13 seeded defects BL-001..BL-013, 13 test functions, empty `inputs/` | ⚠️ a **candidate** for the small deterministic demo-regression gate, and the current P0 fixture — but with one commit and a dirty tree it cannot support fail-before/pass-after |
| `scripts/evaluate_retrieval.py` output | no recorded, reproducible run | ❌ |

**Note on the split.** The demo-regression gate (§18.6) wants a *small, deterministic* artefact; the
discrimination gate wants a *large, labelled* one. One dataset need not serve both. A supplementary
fixture for the first is legitimate and is explicitly considered in O7/O8.

### 18.3 Selection criteria for the evaluation dataset

A candidate dataset is admissible only if it satisfies **all** of the following.

| # | Criterion | Why it is required |
|---|---|---|
| **B1 Provenance** | A named, citable source; a recorded **version or digest** of the exact snapshot used; a licence permitting use, derived-artefact redistribution and embedding | Reproducibility and legal use (`MASTER.md:983-992`; the brief's provenance requirement) |
| **B2 Labels sufficient for the metrics claimed** | For every metric the dataset will support, it must carry — or permit the construction of — the ground truth that metric needs: a relevance relation **with negatives** for retrieval, an affected file/function/symbol for localisation, an execution result for verification | `MASTER.md:969` calls the false-positive rate "the discrimination test — most important single test"; a dataset without negatives cannot support it |
| **B3 Repository reconstructability** | The dataset must support deriving a repository that (a) contains the affected code, (b) has enough history for `commit modifies file` edges and a buggy/fixed revision pair, (c) has a native test runner that can actually be executed | Without this, Plane B cannot be measured at all (`MASTER.md:921-923`) |
| **B4 Executability** | The derived repository must be installable and testable offline or with a bounded, documented dependency set | The repository's own runner is the only producer of pass/fail (`MASTER.md:746`, `:879`) |
| **B5 Sufficient scale** | Enough records to separate a real effect from noise, with the sample size stated | `MASTER.md:948` (U8) is answered by the measurement, not assumed |
| **B6 Label quality is auditable** | The label's provenance is recorded (human label, upstream fix link, inferred), so a confidence tier can be attached | `MASTER.md:975` — the missing-test-detection base rate is a contribution *because* nobody has published one |
| **B7 Honest labelling** | Any record that is synthetic, inferred or adapted is labelled as such at the record level | `AGENTS.md` ("All seeded data carries `synthetic = true` and is labelled in UI"); `MASTER.md:1070` |
| **B8 Licence compatibility for derived artefacts** | Derived code, adapted test files and embedded vectors may be redistributed inside the repository | A dataset used to build a shipped repository fixture must survive that use |

### 18.4 Criteria for the derived repository

| # | Criterion | Requirement |
|---|---|---|
| **C1 It is a real repository** | A genuine git repository with a working build and a native test runner — not a fixture of assertions. It must fail when the bug is present | `sample_repo` today is a hand-authored assertion set whose recorded stdout is a paraphrase, not captured output |
| **C2 Two revisions per bug** | A buggy revision and a fixed revision, so fail-before / pass-after is measurable | `MASTER.md:796`; `sample_repo` has one commit and a dirty tree |
| **C3 Provenance-carrying artefacts** | Every derived file records the dataset record it came from; every code location names the repository SHA it was computed against | `MASTER.md:441-443`, `:199-213` |
| **C4 Labels derived, not hand-authored, wherever possible** | `affected_files` / `affected_symbols` come from the dataset's own fix links or diffs; hand-authored labels are acceptable only when marked as such | Reproducibility of the label set |
| **C5 The derivation is deterministic** | The same dataset snapshot always yields the same repository — the derivation script is committed and re-runnable | Reproducibility |
| **C6 Labels are honest about their scope** | A derived repository can support localisation and execution measurements; it cannot support a claim about a production codebase's bug distribution | `MASTER.md:26` limitations (1) and (2) |

### 18.5 The metrics, and what each needs

**Plane A (retrieval) — `MASTER.md:961-969`:**

| Metric | Why | Ground truth needed | Status |
|---|---|---|---|
| Precision / recall / F1 @k, **with real negatives** | the credibility chart | labelled pairs + negatives | ❌ no usable labelled set today |
| Vector-only vs hybrid vs hybrid+rerank | the three-way comparison `MASTER.md:887` requires | the frozen corpus + a frozen policy | ❌ |
| MRR, Recall@K | retrieval quality | the frozen corpus | ❌ |
| **False-positive rate on unrelated queries** | the discrimination test — `MASTER.md:969` calls it the most important single test | negatives | ❌ |
| Citation correctness **and** coverage | both, or you report the flattering half (`MASTER.md:614`) | the evidence harness | ❌ — and the citation contract is not enforced |
| Latency p50 / p95 per stage | performance | instrumentation | ❌ |

**Plane B (testing / solving) — `MASTER.md:971-980`:**

| Metric | Why | Ground truth needed | Status |
|---|---|---|---|
| **Localisation R@1 / R@5** at file and function | the metric that moves with a code graph | ground-truth file/function labels | ❌ needs the label schema of §18.4 |
| Missing-test-detection base rate | nobody has published one — a contribution | coverage + history | ❌ depends on the coverage chain (§11.5) |
| Issue reproduction rate | whether a generated test reproduces the bug | generated tests | ❌ |
| Coverage delta (line + branch) | deterministic, comparable | coverage | ❌ |
| **Fail-before / pass-after** | the only credible proof a test guards the bug | a buggy/fixed revision pair | ❌ needs criterion C2 |
| Sandbox escapes, timeouts, resource kills | safety, counted not assumed | the `sandbox_runs` audit | ❌ |
| Human approval / rejection rate | whether the suggestions are worth anything | the review queue | ❌ depends on P1.6 |
| **Verification-integrity rate** | *proposed*: the fraction of reports whose stated verdict matches the recorded facts | recorded runs | ✅ **measurable today** |

**The verification-integrity rate is the first gate**, because it is the property the product's
credibility rests on, it is computable today, and it needs no new infrastructure.

### 18.6 The gates

The gate set is stated as **properties**, with numeric thresholds marked *proposed* until measured —
the brief is explicit that an invented threshold must not be presented as an established
requirement.

| Gate | Kind | Threshold |
|---|---|---|
| **Verification-integrity** | correctness property | **100%** — no report may state a verdict its records do not support |
| **Citation correctness** | correctness property | **100%** — an identifier the harness did not retrieve must never appear |
| **Determinism / reproducibility** | correctness property | **100%** — the same frozen snapshot + policy + query must give the same metrics on two runs |
| **Demo regression** | correctness property | **100%** — one frozen submission must reproduce its frozen expected report |
| **Retrieval discrimination** | quality metric | *proposed target, to be set from the first frozen baseline* — must include a **false-positive rate on unrelated queries** |
| **Localisation R@1 / R@5** | quality metric | *proposed target, to be set once a labelled benchmark exists* |
| **Missing-test-detection base rate** | measurement | *to be measured, not gated* — `MASTER.md:942` (U2) records that no published base rate exists |

### 18.7 The frozen artefacts

The evaluation is run against four frozen artefacts, all versioned and all regenerable:

1. **The dataset snapshot** — id, version/digest, and the committed ingestion script.
2. **The normalised corpus** — the `NormalisedRecord` projection, with the adapter version.
3. **The policy snapshot** — the retrieval thresholds, the reranker setting and the verification
   rules that produced each decision, captured verbatim with the results. This replaces the
   hard-coded `policy_version = "v1"` (`shared/api_contracts/models.py:321`).
4. **The expected results** — the frozen baseline the harness compares against.

### 18.8 Mandatory measurement hygiene

Carried forward unchanged from `MASTER.md:982-992`:

1. **De-bias any model judge** — randomise candidate order, align lengths, multiple trials.
2. **Realistic candidate distributions** — not 99 negatives per query.
3. **De-duplicate evaluation against training by text.**
4. **Strong baselines as mandatory companions** — BM25-only beside hybrid; a text baseline beside
   any learned method.
5. **Stratify duplicate metrics by textual dissimilarity.**

And the standing caveat: **every number produced on synthetic, derived or fixture data must be
labelled as such** (`MASTER.md:1070`, `AGENTS.md`).

### 18.9 Proposed targets — *proposed, not established*

| Metric | Proposed target | Basis |
|---|---|---|
| Verification-integrity rate | **100%** | a correctness property, not a quality score |
| Citation correctness on emitted identifiers | **100%** | an identifier the harness did not retrieve must never appear |
| Test-execution reproducibility | 100% of runs identical on the same SHA and command | a determinism property |
| Pipeline success rate | *to be set from the first frozen baseline* | — |
| Retrieval precision@10 with real negatives | *to be set from the first frozen baseline* | no measured baseline exists; **no number is invented here** |
| Localisation R@1 | *to be set once a labelled benchmark exists* | no benchmark exists |

**No acceptance threshold is asserted that has not been measured.** Every "to be set" row is an open
item for the dataset-selection ticket.

## 19. Failure modes, security risks, graceful degradation and fallback behaviour

### 19.1 The failure catalogue from the architecture

`TECHNICAL_ARCHITECTURE.md:541-556` specifies the degradation table. Verified coverage:

| Failure | Detection | Required degradation | Present? |
|---|---|---|---|
| tree-sitter parse error | `root_node.has_error` | fall back to line-window chunking | ❌ no tree-sitter; `ast` parse errors are skipped and counted |
| Graphify unavailable | import/CLI failure | use `code_edges` only; report the reason | ⚠️ the fallback renderer exists (`origin: buglens`) and the reason is a limitation — but `code_edges` does not exist |
| Coverage tool missing | build warning | skip coverage; mark `coverage_map` stale | ❌ no coverage at all |
| Patch-agent timeout | host-side wall-clock kill | report unverified; **do not retry automatically** | ❌ not built |
| LLM unavailable | API error | queue for retry; **do not silently fall back to a weaker model** | ✅ the heuristic fallback is **labelled** (`source=heuristic` vs `source=llm`); `llm_calls.error` records the failure |
| Sandbox escape | audit-log alert | kill container; alert the operator; preserve `sandbox_runs` | ❌ no sandbox, no `sandbox_runs` |
| PostgreSQL unavailable | connection error | queue writes; do not lose data | ⚠️ retrieval degrades honestly (via `failures`), but `ok: true` misreports it (P0.3) |
| Embedding model download failure | build error | use a smaller model; mark quality as degraded | ✅ the TF-IDF fallback exists and is labelled (`embedding_backend: "tfidf-fallback"`) |

**"Every degradation is logged and visible in the dashboard. The system never silently falls back to
a less trustworthy path"** (`TECHNICAL_ARCHITECTURE.md:554-555`). The `embedding_backend` and
`reranker` labels, and the per-retriever limitations, are that mechanism working. The `ok: true`
defect is the one place it fails today.

### 19.2 Security risks, ranked by reality

| # | Risk | Reality | Control | Priority |
|---|---|---|---|---|
| **S1** | **Credential exposure to executed code** | `env=os.environ.copy()` hands the analysed repository's code the orchestrator's API keys, as root, with unrestricted network | explicit environment allow-list; repository allow-list; containerised execution; the report names the posture | **P0.7** |
| **S2** | **Prompt injection through ticket text, logs or repository content** | The LLM receives untrusted text with no documented delimiting; the plan prompt exists (`ai/prompts/planner_prompt.py`) but the wrapping is untested (`build_user_prompt` has no test) | treat retrieved content as data, never instructions (`MASTER.md:1000`); read-only tools; MCP allowlist | P1 (add a test at minimum) |
| **S3** | **Model-authored identifiers presented as fact** | `facts[]` are free-form strings with no validation | the citation contract (§13.2) | **P0.4** |
| **S4** | **Untrusted code affecting the host** | no isolation; the runner executes in the repository's directory | the sandbox (P0.7) | **P0.7** |
| **S5** | **Repository path from an untrusted source** | `repo_path` is correctly rejected at the API (`extra="forbid"`); the server config path is trusted | keep it that way; never add a caller-supplied path | preserve |
| **S6** | **Secrets in logs or API responses** | the `.env` values are not echoed; the settings page shows literals, not real keys | preserve; never surface a secret | preserve |
| **S7** | **Poisoned retrieval corpus** | Jira is writable by anyone in the org; all current corpus data is synthetic and labelled | cited evidence limits the blast radius; poisoning detection is explicitly Future (`MASTER.md:1003`) | deferred |
| **S8** | **Cross-tenant leakage** | not applicable — single-tenant by design (`MASTER.md:1004`) | — | — |
| **S9** | **Unauthorised external write** | the Jira/GitHub clients are unwired; no write path exists | keep the four approval boundaries | P1.6 |

### 19.3 Graceful-degradation rules that must be preserved

1. **An empty result is not a failure** — and a failure is not an empty result. Today the report
   conflates them (P0.3).
2. **A stage that did not run is `SKIPPED` with a reason**, never `DONE` with an empty result.
3. **A degraded path is labelled**, never presented as the full path — the `embedding_backend`,
   `reranker` and `origin` fields are the model to copy.
4. **A model that failed is recorded as failed** — `llm_calls.succeeded=false` with the error, and
   the report states which reasoning source was used.
5. **Abstention is a first-class outcome** (`MASTER.md:637`).
6. **No silent retries of a patch agent**; no silent downgrade of a model.

---

## 20. Open Wayfinder decisions, unresolved uncertainties, and human actions needed

### 20.1 The map and its tickets

**Map:** [`.scratch/buglens-next-phase/map.md`](../../.scratch/buglens-next-phase/map.md)

| Ticket | Type | State | Blocks |
|---|---|---|---|
| [What does the backend, API and AI layer actually implement?](../../.scratch/buglens-next-phase/issues/01-backend-api-ai-audit.md) | research | **resolved** | 05 |
| [What does the retrieval plane actually do, and what labelled corpus exists?](../../.scratch/buglens-next-phase/issues/02-retrieval-corpus-audit.md) | research | **resolved** | 05, 07, 10 |
| [What does the code-intelligence plane actually execute?](../../.scratch/buglens-next-phase/issues/03-code-intelligence-audit.md) | research | **resolved** | 05, 08, 10 |
| [What does the frontend actually render, and is the demo reproducible?](../../.scratch/buglens-next-phase/issues/04-frontend-demo-audit.md) | research | **resolved** | 05 |
| [What is the reproducible cold-start runbook for the current stack?](../../.scratch/buglens-next-phase/issues/05-reproducible-runbook.md) | task | **open** | — (frontier) |
| [What is the defensible 24-hour delivery slice?](../../.scratch/buglens-next-phase/issues/06-delivery-scope-lock.md) | grilling | **resolved** — P0 ratified | — |
| [Which runtime is canonical for the next phase?](../../.scratch/buglens-next-phase/issues/07-runtime-target.md) | grilling | **resolved** — PostgreSQL-first | — |
| [What isolation posture is acceptable for test execution?](../../.scratch/buglens-next-phase/issues/08-test-execution-isolation.md) | grilling | **resolved** — minimal isolation + disclosure | — |
| [Is delegated patch generation in or out of the next slice?](../../.scratch/buglens-next-phase/issues/09-patch-agent-in-or-out.md) | grilling | **resolved** — out | — |
| [What is the evaluation strategy, and what criteria select the frozen dataset?](../../.scratch/buglens-next-phase/issues/10-evaluation-corpus-and-gates.md) | grilling | **resolved** — dataset-agnostic strategy + criteria | 12 |
| [Obtain and inspect the candidate evaluation dataset…](../../.scratch/buglens-next-phase/issues/11-evaluation-dataset-assessment.md) | task | **open** | 12 (frontier, needs the dataset) |
| [Which dataset and derived repository become the frozen evaluation set?](../../.scratch/buglens-next-phase/issues/12-frozen-evaluation-set-selection.md) | grilling | **open** | — (blocked by 11) |

**Resolved research artefacts:**
[`backend-ai-audit.md`](research/backend-ai-audit.md) ·
[`retrieval-data-audit.md`](research/retrieval-data-audit.md) ·
[`code-intelligence-audit.md`](research/code-intelligence-audit.md) ·
[`frontend-demo-audit.md`](research/frontend-demo-audit.md)

**Frontier:** two tickets — 05 (the cold-start runbook) and 11 (the dataset assessment). 12 follows
11.

### 20.2 Human actions needed, in priority order

| # | Action | Status |
|---|---|---|
| **H1** | Ratify or amend the P0/P1/P2 scope in §6 | ✅ **done 2026-10-20 — P0 ratified** |
| **H2** | Choose the runtime and the offline story | ✅ **done 2026-10-20 — PostgreSQL-first** |
| **H3** | Accept or reject the security posture for test execution | ✅ **done 2026-10-20 — minimal viable isolation + honest disclosure** |
| **H4** | Decide whether patch generation is in scope, and the Python floor | ✅ **done 2026-10-20 — out; Python stays at 3.11** |
| **H5** | Choose the evaluation corpus and the gate metrics | ✅ **done 2026-10-20 — the *strategy* is dataset-agnostic and fixed; the *corpus* is deferred to tickets 11 → 12** |
| **H6** | Confirm the candidate dataset's licence permits use, derived-artefact redistribution and embedding | ⬜ **open** — assessed in ticket 11 against criterion B1/B8 |
| **H7** | Decide whether the canonical documents are amended or the code is changed to match them for **LangGraph, tree-sitter, PageRank and the React 19 / Vite 8 / Tailwind 4 stack** | ⬜ **open** — the runtime half is settled by H2; the rest falls to Slice 0's wording decision |
| **H8** | Approve the wording of what `VERIFIED` means | ⬜ **open** — the policy text becomes user-facing truth; needed before Slice 4 |

### 20.3 Uncertainties this specification could not close

| # | Uncertainty | Why it is open | Where it will be closed |
|---|---|---|---|
| U1 | Whether the hybrid-search numbers are actually good | PostgreSQL was not available in this environment, so the 5 DB-backed tests were skipped and no live retrieval was measured | ticket 05 (the runbook) |
| U2 | Whether the `graphifyy 0.9.91` CLI behaves identically in a clean environment | The live run used the existing install | ticket 05 |
| U3 | The candidate dataset's licence terms and its label availability | the dataset has not been identified or inspected | ticket 11 |
| U4 | Whether the dataset's defects can be turned into an executable repository, and at what scale | not investigated | ticket 11 |
| U5 | Whether `npm ci` actually fails on the lockfile drift | not executed (`npm install` state was used) | ticket 05 |
| U6 | The exact behaviour of `sample_repo`'s test suite on the *pinned* (buggy) commit — the live run used the dirty, fixed working tree | not measured | Slice 1 |
| U7 | Whether the 500-document synthetic corpus contains usable duplicate pairs, and how many | the corpus has no explicit label field; labels were inferred from template structure | Slice 6's provisional adapter |
| U8 | Whether the eventual corpus can support localisation measurement at all (`MASTER.md:948`) | no corpus chosen yet | ticket 12 |
| U9 | Whether the existing Flask corpus / `sample_repo` survive as supplementary fixtures | deliberately not decided | ticket 12, per artefact |

### 20.4 What this document is, precisely

**The Wayfinder route is charted, and the decisions that gate the delivery are resolved.** The
delivery scope, the runtime, the isolation posture, the patch-agent scope and the evaluation
strategy are all ratified. What remains open is a **task** (the dataset assessment) and the
**selection decision that follows it** — both downstream of an artefact that does not yet exist.

What **is** settled, on evidence, and needs no further decision:

- What exists, what does not, and where the evidence for each claim is (§3).
- Where the canonical documents are wrong (§4.2) — sixteen documented conflicts.
- The defects that deserve a decision-maker's attention — the always-`NEEDS_REVIEW` verdict, the
  empty commit SHA, the `ok: true` misreport, the corpus/repository mismatch, the zero-isolation
  runner, the missing verification function, the unenforced citation contract.
- The contracts (existing and proposed) that the next implementation must satisfy (§10, §15).
- The dependency-ordered slices and their acceptance criteria (§16, §17).
- The evaluation method, its selection criteria and its gates — in a form that does not depend on
  which dataset arrives (§18).
- The **scope** of the next delivery, the runtime, the isolation posture, the patch-agent scope
  and the evaluation strategy — **ratified**, with the reasoning preserved so they can be
  re-argued if the evidence changes.

## 21. Explicit deferred work and future roadmap

### 21.1 Deferred beyond the next delivery

| Item | Prerequisite | Priority |
|---|---|---|
| Coverage instrumentation → `coverage_map` | P0.1 + P1.7 | P2.1 |
| Missing-regression-test detection (`none`/`partial`/`covered`) | P2.1 | P2.2 |
| Coverage-guided test generation | P2.2 | P2.3 |
| Personalised PageRank ranking | P1.3/P1.4 + a demonstrated benefit | P2.4 |
| `tree-sitter` adoption | a decision (H7) | P2.5 |
| Duplicate detection, regression detection, log-signature matching, triage-with-abstain, release-risk scorecard | P0.5 (the harness and the measurement first) | P2.6 |
| **Selection of the evaluation dataset and its derived repository** | the dataset must be obtained and inspected (ticket 11) | tickets 11 → 12 — **not this slice** |
| Live Jira / Confluence / GitHub ingestion | credentials + rate-limit headroom | P2.7 |
| LangGraph orchestration with checkpointing | a decision (H7) | P2.8 |
| MCP read-only server | — | P2.9 |
| Real Playwright E2E coverage | removing the invalid recorded artefacts (Slice 0) | P2.10 |
| gVisor / remote-VM isolation tiers | the on-ground hardened Docker tier | post-hackathon |
| Human-labelled gold set for localisation and reproduction metrics | the labelled-corpus decision (H5) | post-hackathon |
| Global sensemaking via a RAPTOR-shaped summarisation tree | global questions proving important | post-hackathon (`MASTER.md:1062`) |

### 21.2 Permanently out of scope

Everything in §8.2 — the rejected architectures, and autonomous merge or deploy.

---

## 22. Definition of done and final handoff instructions

### 22.1 Definition of done for the next delivery

The next phase is **done** when **all** of the following are true, and each is observable:

1. **Reproducible.** A clean checkout, following only the documented commands, reaches a running
   system with seeded data and produces a report. CI is green.
2. **Pinned.** Every run record and every evidence record names the commit SHA it was computed
   against, and the analysed tree provably matches it.
3. **Honest.** A failed, blocked or skipped stage is reported as such, with a reason. A retrieval
   that did not run is distinguishable from a retrieval that found nothing. No report states a
   verification its records do not support.
4. **Verdicted.** The verdict is a deterministic, model-free function over validated facts, with a
   versioned policy, and `VERIFIED` is reachable and means what §11.4 says it means.
5. **Connected.** A historical match points at files that exist in the analysed repository, and the
   report distinguishes historical evidence from current-code evidence.
6. **Measured.** A dataset-agnostic harness, a frozen corpus + policy + expected-results set with
   real negatives, and a reproducible baseline exist. Every metric in the report is labelled as
   synthetic, derived or real.
7. **Safe.** No orchestrator credential reaches the executed child process, and the report names
   the isolation posture that was used.
8. **Honest in writing.** The canonical documents' status claims match reality, and `ruff check`
   exits 0.

### 22.2 Handoff instructions for the next implementation agent

**Read in this order:**

1. **This document**, §3 (what exists), §4.2 (where the docs are wrong), §6 (the scope), §10 (the
   contracts), §16 (the slices), §17 (the acceptance criteria).
2. **The map** — [`.scratch/buglens-next-phase/map.md`](../../.scratch/buglens-next-phase/map.md) —
   for the decision context and what is still open.
3. **The research corpus** — [`.scratch`/research](research/) — for the `path:line` evidence behind
   every claim. Re-verify anything load-bearing before you rely on it; the audit was a point-in-time
   snapshot.

**Working rules:**

- **Do not trust `MASTER.md`'s status section.** It is wrong in sixteen documented ways (§4.2).
  The *decisions* in `MASTER.md` still stand; the *descriptions of the implementation* do not.
- **Preserve the honesty machinery.** The stage summaries, the reasoning-source labels, the
  `embedding_backend` / `reranker` / `origin` labels, the per-retriever limitations, the explicit
  unknowns — these are the product. Do not "simplify" them away.
- **Do not let a model string become a fact or a verdict.** If you touch the LLM path, add the
  citation check.
- **Never fabricate a result.** If a stage cannot run, mark it `SKIPPED` with a reason and put it
  in `limitations`.
- **Change `shared/` only with the contract paperwork.** `docs/api/API_CONTRACTS.md` in the same
  pull request. Change the schema only with a migration **and**
  `docs/database/DATABASE_DESIGN.md`.
- **Do not re-open a rejected architecture** without an evidence-backed reason and an explicit
  human decision (§8.2).
- **Do not commit, push, merge or deploy from a planning or implementation session without
  explicit instruction.** The phase brief forbids it.

**First three actions, in order:**

1. Read §4.2 and fix Slice 0 (documentation truth + `ruff` + repository hygiene). Cheap, and it
   prevents the next agent repeating this audit.
2. Answer the three remaining human actions in §20.2: **H6** (the dataset's licence), **H7** (amend
   the documents or change the code for LangGraph / tree-sitter / PageRank / the frontend stack),
   and **H8** (the wording of what `VERIFIED` means). H8 blocks Slice 4; the other two block
   Slice 6 and Slice 0's wording respectively.
3. Start Slice 1 (pin the revision). It is the prerequisite for the most downstream work, and
   until it lands, every result the system produces is unanchored.

**If the Kaggle dataset arrives while the implementation is in flight:** run ticket 11
(`docs/wayfinder/research/evaluation-dataset-assessment.md`) against it, then take ticket 12 to
select the frozen set. Neither blocks the P0 slices — that is the point of the dataset-agnostic
design. Do not switch the harness to a specific dataset's schema; write an adapter.

### 22.3 What this specification deliberately does not contain

- An hour-by-hour schedule. The dependency order in §16 is the schedule; effort estimates would be
  guesses.
- Invented acceptance thresholds. Where a number has not been measured, §18.9 says "to be set".
- **A chosen evaluation corpus.** The strategy, the criteria and the gates are fixed; the corpus
  is deliberately deferred to tickets 11 → 12, because the dataset has not yet been inspected.
- Any implementation. This document specifies; it does not build.

---

*End of specification. Version 1.1, 2026-10-20. The Wayfinder route is charted; the four
delivery-gating decisions (scope, runtime, isolation, patch-agent) and the evaluation strategy are
resolved, leaving two open tickets (05 and 11, plus 12 which follows 11) and three human actions
(H6, H7, H8) listed in §20.2.*
