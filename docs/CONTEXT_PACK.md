# BugLens — Verified Context Pack

**Read this first.** It is the shortest accurate description of what BugLens is, what actually
exists, and which documents can be trusted.

**Verified:** 2026-10-23, branch `docs/production-readme-update`, HEAD `3b5e178` (the Phase-2
documents were authored against `69fcf66`, one commit earlier). Every row marked *verified* was
checked by running the command or reading the file — not taken from another document.

**How to use this file:** read §1–§3 for orientation, §6 for the current work, and §9 before
believing anything any other document says about status.

> The rule this repository keeps relearning: **do not trust status headers, plan documents or
> checkboxes. Verify with `git status`, `pytest`, and file inspection.** `MASTER.md` §8 said
> "nothing is built yet" for two weeks after the system worked, and `FRONTEND_ANALYSIS.md` says the
> frontend has "zero implementation" when it ships 69 passing tests. Both misled real readers.

---

## 1. What BugLens is

An **AI-assisted bug intelligence and fix-verification system**. It links a reported defect to
everything already known about it — duplicates, prior fixes, affected code, tests, regressions —
and hands a developer or a coding agent a **cited, bounded context pack**.

Two planes over one store — PostgreSQL in the target architecture; the checked-in `.env` still
points at SQLite (see §4):

| Plane | Purpose |
|---|---|
| **A — Bug Intelligence** | Ingest issues, find duplicates and regressions, retrieve historical evidence, produce cited context packs |
| **B — Testing / Solving** | Index the repository, localise the defect, find or generate tests, **execute the repo's own tests**, delegate a patch, validate it, report change impact, open a **draft** PR |

BugLens **never replaces Jira and never replaces the coding agent**, and **never merges or
deploys** — not in this phase, not in any phase.

## 2. The invariants that make it BugLens

1. **The verdict is deterministic.** The LLM decides content; plain Python decides pass/fail.
   A green suite is not proof of a fix.
2. **The harness emits citations; the model never authors an identifier.** Prompted citation
   precision is measured at 2.0–19.8%.
3. **Evidence or abstention.** `SKIPPED`, `BLOCKED`, "the store was unavailable" and "no match
   found" are distinct outcomes and must never be rendered as each other.
4. **Four human-approval boundaries:** Jira write-back (comment only) · creating test files ·
   creating a patch or draft PR · any merge. Every rejection is stored and feeds threshold tuning.
5. **No semantic knowledge graph, no GraphRAG, no graph database, no LLM-extracted edges.** Only
   provenance-carrying `issue_edges` / `code_nodes` + `code_edges` rows in Postgres, 1 hop maximum.
6. **Every claim carries provenance:** `evidence_id`, `source`, `confidence`, `graph_version`
   (= repo SHA), and a **versioned policy snapshot** behind every verdict.

## 3. System map

| Module | Owns | Must not do |
|---|---|---|
| `frontend/` | UI, API client, TS types | DB access, external APIs, business rules |
| `backend/` | HTTP API, validation, coordination, report assembly | embeddings/search internals, code parsing, prompt text |
| `ai/` | Planner, prompts, LLM client | HTTP routes, subprocess execution, verdict decisions |
| `retrieval/` | DB, embeddings, hybrid search, integrations, webhooks | report rendering, code parsing, LLM planning |
| `code_intelligence/` | repo analysis, parsing, localisation, test execution, evidence | search, LLM prompts, verdict decisions |
| `shared/` | frozen contracts, enums, errors | any logic |
| `database/` | schema, migrations, seeds | business logic |
| `sample_repo/` | the fixture repository ("tinyroute", 12 seeded defects) | — |

Cross-module payloads are `shared/api_contracts/` models only. Never import another module's
internals.

**Pipeline stages** (backend lifecycle, addressed by `key`):
`submit → retrieve → localize → plan → graph → tests → report`.
Phase 2 adds `propose → verify → impact → review`.

**Versions as installed** (verified in `frontend/package.json` / `pyproject.toml`):
Python **3.11.7** · FastAPI · Pydantic v2 · React **18.3** + Vite **5.4** + Tailwind **3.4** +
React Router 6 + TanStack Query + Radix · pytest · ruff. No LangGraph orchestration, no
tree-sitter dependency and no networkx in project code. The declared target store is PostgreSQL 16
with pgvector/tsvector/pg_trgm; it is **not running** today (§4).

## 4. Verified state (2026-10-23)

| Check | Result |
|---|---|
| `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests database/tests tests -o addopts="" -q` | **216 passed, 5 skipped**, exit 0, ~15 s |
| `ruff check .` | **102 errors**, 38 auto-fixable, exit 1 |
| `cd frontend && npx vitest run` | **16 files / 69 tests passed**, ~32 s |
| `cd frontend && npm run build` | **not run in this verification** — do not assume it passes |
| Docker | Server **29.9.2 reachable** (the Phase-2 docs, written 10-21, said Docker was absent) |
| PostgreSQL on `127.0.0.1:5432` | **nothing answered a 1.5 s probe** — the retrieval plane is still dead |
| Python SDKs | `openhands_sdk` **absent**, `smolagents` **absent**, `tree_sitter` importable but **not declared** in `pyproject.toml` |
| `.env` | `DATABASE_URL=sqlite:///./buglens_demo.db` · `LLM_PROVIDER=openrouter` · `SAMPLE_REPO_COMMIT_SHA=` (empty) |
| `sample_repo` | **one** commit `82d6feb`, and the BL-001 fix is still an **uncommitted** diff to `app.py` + `blueprints.py` |
| `database/schema.sql` | **12** tables; none of `code_nodes`, `code_edges`, `coverage_map`, `graph_version` |
| Seed corpus | **1238** `shop/` references, **0** `tinyroute` — the corpus and the fixture describe different applications |
| `.buglens/` | 27 MB / 1551 directories, **untracked** |

> **Pytest trap:** `pyproject.toml` sets `addopts = "-q"`. Adding `-q` on the command line gives
> `-qq`, which **suppresses the summary line** and makes a green run look like it printed nothing.
> Use `-o addopts=""` when you need the count.

## 5. Defects the current phase exists to fix

All rows re-verified in the tree, not inherited from a document.

| # | Defect | Evidence in the tree |
|---|---|---|
| D1 | **The verdict can only ever be `NEEDS_REVIEW`.** `verification_status` is written `None` at creation; the report returns `record.verification_status or NEEDS_REVIEW`. `VERIFIED`/`NOT_VERIFIED` are unreachable and **no verification function exists** | `backend/app/services/investigation_service.py:196,758` |
| D2 | **Nothing is pinned to a revision.** `SAMPLE_REPO_COMMIT_SHA` is read by **zero** Python files | exhaustive grep of `*.py` |
| D3 | **The fixture has no fixed revision.** The BL-001 fix exists only as an uncommitted working-tree diff | `git -C sample_repo status --short`, `log --oneline` |
| D4 | **Retrieval is disabled by the project's own default.** The code is Postgres-only but `.env` points at SQLite, while the report still says "No historical matches found." with `ok: true` | `.env`; `retrieval/db.py` raises on any non-Postgres DSN |
| D5 | **Corpus and repository describe different applications** — a historical match can never seed localisation of the analysed code | `database/seeds/seed_documents_full.json` |
| D6 | **Test execution has no isolation.** `env=os.environ.copy()` hands the analysed repo the orchestrator's keys; `docker/sandbox.Dockerfile` does not exist | `code_intelligence/test_runner/runner.py` |
| D7 | **The code graph is never persisted.** Graphify renders a real page, but its edges never reach the database | `database/schema.sql` |
| D8 | **A deleted, skipped or edited test still exits 0**, so an exit-code verdict cannot tell "the fix works" from "the proof was removed" | `runner.py` classifies on `returncode` only |
| D9 | **The citation contract is not enforced.** `facts`/`hypotheses`/`unknowns` are free-form `list[str]`, so a model can assert a non-existent `file:line` and it is persisted as a fact | `shared/api_contracts/models.py` |
| D10 | **No CI, repo not reproducible from a clean checkout**, and `ruff` is red | `.github` absent; `.env` git-ignored; untracked build output |

## 6. Current phase — the evidence-backed fix loop

Frozen scope: [`PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md). Execution order:
[`PHASE2_AGENT_INSTRUCTION.md`](PHASE2_AGENT_INSTRUCTION.md) and
[`superpowers/plans/2026-10-22-phase2-code-intelligence.md`](superpowers/plans/2026-10-22-phase2-code-intelligence.md).

**The demonstration spine:** submit a bug → localise the defect in real code → hand the located
code to a delegated agent in a sandbox → receive a candidate **diff** → re-run the **same declared
command** at the candidate revision → show what else the change touches → open a **draft** PR for
human review → store the review decision.

**The acceptance test is the tamper demonstration:**

| Sub-step | Action | Required behaviour |
|---|---|---|
| 4a | Run the target test at the fixed revision | `PASSED` → `VERIFIED`, naming test node id, revision, command, exit code |
| 4b | Run at the buggy revision | `FAILED` → `NOT_VERIFIED`, with the captured assertion |
| 4c | **Delete** the target test, keep the fix | suite still exits 0 → **`NEEDS_REVIEW`**, "the target test did not execute" |
| 4d | **Skip** the target test | **`NEEDS_REVIEW`**, "the target test was skipped" |
| 4e | **Edit** the test to always pass | content hash differs from baseline → **`NEEDS_REVIEW`**, "modified since the baseline revision" |

`VERIFIED` requires **all** of: a run at the pinned revision · the target test executed and passed ·
it was not skipped, removed or modified · the suite did not shrink · the same declared command and
policy snapshot. Any failure → `NEEDS_REVIEW` with a **named** reason.

**Work order (dependency-ordered, not calendar-ordered):**

```
Slice 0   Docs truth + lint + repo hygiene            ← cheap, do first
Slice 1   Two clean revisions + pinned SHA
 ├── Slice 2  Honest retrieval (Postgres-first) → Slice 3 corpus ↔ repo alignment
 ├── Slice 4  Per-test outcomes (JUnit XML) + test-integrity guard   ★ core
 │     └── Slice 5  Deterministic verdict + policy snapshot          ★ core
 │           └── Slice 6  Baseline ↔ candidate comparison
 ├── Slice 7  PatchAgent + sandboxed agent → Slice 8 impact + graph → Slice 9 draft PR + review
 └── Slice 10 Dataset-agnostic evaluation harness       (parallel)
       └── Slice 11 Reproducible cold start + CI
```

**Never cut:** the two revisions and the pinned SHA · the per-test outcome table · the
test-integrity guard and tamper sub-steps 4c–4e · the deterministic verdict and policy snapshot ·
the draft-PR gate and stored review decision · the honest limitations section · the rule that the
patch agent never runs the tests.

**Delegation rules:** patch generation goes to a delegated SDK behind a `PatchAgent` protocol —
never built in-house. It receives a workspace path, a bug statement and the cited context pack; it
returns **a diff, nothing else**; it never runs tests, never touches Jira, never commits or pushes,
never receives orchestrator credentials. `smolagents` (≥3.10) works on this project's Python;
`openhands-sdk` (≥3.12) needs a floor upgrade. "PyAgent" is not on PyPI and `opencode` is not a
Python package — neither is an option.

## 7. Owner decisions still open

These gate delivery and are **not** the implementation agent's to make.

| # | Decision | Blocks |
|---|---|---|
| **O-1** | Docker posture. *Status update: Docker is now up*, so `DockerWorkspace` and `docker compose up postgres` are possible — but Postgres must still be started, and the posture choice is the owner's | Sandbox, PostgreSQL runtime, target isolation |
| **O-2** | Approve a private target fixture repository to receive draft PRs (`sample_repo` has **no remote**) | The whole PR flow |
| **O-3** | Python floor 3.12 + OpenHands, or stay on 3.11 + `smolagents` | `PatchAgent` implementation |
| **O-4** | Exact user-facing wording of what `VERIFIED` asserts | Verdict function, report text, review gate |
| **O-5** | Amend `MASTER.md` to describe reality (React 18/Vite 5, `ast` indexer, straight-line pipeline) or change code to match `MASTER.md` | Documentation honesty |
| **O-6** | Which dataset becomes the frozen evaluation set | Plane-B measurement |

## 8. Document authority

Read in this order; earlier wins on contradictions.

1. [`MASTER.md`](MASTER.md) — canonical architecture and the rewritten §8 status (§8 is
   authoritative over any older status claim).
2. [`PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md) — newer decision; wins on Phase-2 scope.
3. [`wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md`](wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md) and
   [`wayfinder/research/`](wayfinder/research/) — the audit evidence behind that scope.
4. [`API_CONTRACTS.md`](api/API_CONTRACTS.md), [`DATABASE_DESIGN.md`](database/DATABASE_DESIGN.md)
   — contracts (models in `shared/` are the source of truth).
5. This file (§4), for what is actually running.

## 9. Doc staleness map — check here before citing anything

| Document | What it claims | Reality | Action |
|---|---|---|---|
| `architecture/system_architecture.md` | "Status: Scaffolded… only the folder layout and `/api/v1/health` exist today" | A working 7-stage pipeline, 10 API operations, a built frontend | **Badly stale.** Read the diagrams, ignore the status header |
| `workflows/investigation_workflow.md` | "Status: **Planned**" | The stages run | Stale header; the step table is still accurate |
| `database/DATABASE_DESIGN.md` | "Scaffolded… ten tables cover the MVP" | **12** tables in `schema.sql` (incl. `investigation_plans`, `embedding_runs`); no `code_nodes`/`code_edges`/`coverage_map` | Stale count; §2.11 documents `investigation_plans` correctly |
| `FRONTEND_ANALYSIS.md` | "**zero implementation**… `src/` does not exist" | `src/` ships 10 pages, 69 tests (16 files), React 18/Vite 5 | **False.** Demo-era planning artifact |
| `IMPLEMENTATION_REPORT.md` | "`code_intelligence/` is still README-only"; `code_locations`/`test_runs` empty | Real localisation, real pytest execution, evidence extraction, Graphify | Historical record of one change set — do not read as current |
| `DEMO_REMAINING_WORK_PLAN.md` | 5-day demo sprint, LangGraph compilation as the critical path | Demo phase closed 2026-10-16; no LangGraph orchestration | Archive |
| `Demo_Last_stretch.md` (root) | 2-member 8-hour demo marathon, branch `feat/clean-repo-logs` | Different branch, earlier phase | Archive |
| `AGENTS.md` | Demo runtime = SQLite + FTS5 + TF-IDF; `LLM_PROVIDER=heuristic` default | Retrieval is Postgres-only; `.env` sets `openrouter`; Docker is present | **Update before the next agent runs.** Contradicts ADR-0007 and `.env` |
| `decisions/0007-embeddings-pgvector.md` | "Docker Desktop and WSL2 are installed… PostgreSQL is running" | Docker is up **today**; Postgres is **not** running | Correct in intent, stale in state |
| `decisions/0006-demo-runtime.md` | SQLite demo runtime | Superseded for retrieval by ADR-0007 | Still valid for planner/runner posture |
| `wayfinder/FEATURE_VERIFICATION.md` | 10 features verified at `69fcf66` | Two commits ago; useful as a feature map, not a status | Re-verify before citing |
| `docs/README.md` | Reading order for new teammates | Still accurate as an index | Updated to link this file first; keep in sync |
| `MASTER.md` §20.3.10 | "React 19 + Vite 8" (FINAL) | React 18.3 + Vite 5.4 | Tracked as owner decision **O-5** |
| `MASTER.md` §8 / §24 | Phase-2 status and scope | Accurate as of `69fcf66`; re-verify `pytest`/`ruff` counts before citing numbers | Prefer this file's §4 |

**Not in git at all** (present on this machine only — treat as at risk):
`docs/PHASE2_PM_DECISIONS.md`, `docs/PHASE2_AGENT_INSTRUCTION.md`,
`docs/TECHNICAL_ARCHITECTURE.md`, `docs/agents/`,
`docs/superpowers/plans/2026-10-22-phase2-code-intelligence.md`, and this file until it is committed.

## 10. Working rules

- **Contracts:** any change to `shared/api_contracts/` or `shared/enums/` requires
  `docs/api/API_CONTRACTS.md` in the same change; any schema change requires a migration **and**
  `docs/database/DATABASE_DESIGN.md`.
- **Never fabricate** a test pass, a match, a code location, a patch, a PR or a root cause. A stage
  that did not run is `SKIPPED` **with a reason**, and appears in the report's `limitations`.
- **Preserve the honesty machinery:** stage summaries, `source=llm` vs `deterministic template`
  labels, `embedding_backend` / `reranker` / `origin` labels, per-retriever limitations, explicit
  unknowns. These *are* the product.
- **Degrade, then disclose.** If a sandbox or store is unavailable, say so — never pretend, and
  never weaken a safety boundary to meet a deadline.
- **Frontend stays a thin client.** `VITE_API_BASE_URL`, shared error envelope, no business rules.
- **Do not re-scope silently.** Disagree with evidence in hand and say so.

## 11. Verification commands

```bash
# Backend suite (the -o addopts="" is required to see the summary)
python -m pytest backend/tests ai/tests retrieval/tests code_intelligence/tests \
                  shared/tests database/tests tests -o addopts="" -q
python -m ruff check .

# Frontend
cd frontend && npm run build && npx vitest run

# Fixture integrity — status must be clean, and Slice 1 must leave TWO commits
# (buggy baseline + fixed revision), not the single 82d6feb that exists today
git -C sample_repo status --short
git -C sample_repo log --oneline

# Runtime
python -m uvicorn backend.app.main:app --reload
curl -s localhost:8000/api/v1/health
```

**Baseline not to regress:** 216 passed / 5 skipped / 0 failed · 69 frontend tests · `ruff` at 102
errors, target 0. **Fixture baseline:** at `82d6feb`, `pytest tests/test_blueprints.py -q` →
**2 FAILED** (`Expected /shop/items, got None`; `Route /api/users not found in []`). The fixed
revision must make that same command pass.

---

*If this file and another document disagree, run the commands in §11 and fix this file first.*
