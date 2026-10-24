# BugLens Phase 2 — Project Manager Audit & Scope Decisions

**Decision date:** 21 October 2026
**Decision owner:** Project Manager
**Supersedes:** `oracle_reference/BUGLENS_DEMO_PM_DECISIONS.md` (15 Oct 2026, demo phase — closed)
**Repository verified at:** commit `69fcf661cdd6667e4cfefccd5446cbd481b2fefd`, branch
`docs/production-readme-update`
**Purpose:** Freeze a feasible, evidence-based scope for the next phase — the **evidence-backed fix
loop** — and record the contracts every member must implement against.

> **Do not trust checkboxes, plan documents, or status headers. Verify with `git status`, `pytest`,
> and actual file inspection.** This document was written against a live repository and a live
> server; every row below is evidence-backed. Where it contradicts `docs/MASTER.md`, this document
> is the newer decision and `MASTER.md` has been updated to match.

---

## 1. Audit boundary and evidence quality — VERIFIED AGAINST THE ACTUAL REPO

The demo phase closed with a working end-to-end slice. A live investigation was executed on
2026-10-20 against commit `69fcf66` and produced a real report. Here is what is **actually** true
today, and what is missing.

| Component | Actual Status | Evidence |
|-----------|---------------|----------|
| API surface | ✅ WORKING | **10 operations** verified from `openapi.json`: health, POST/GET investigations, report, graphify (html/meta/report), metrics, search, webhooks |
| Investigation pipeline | ✅ WORKING | 7 stages executed live: `submit → retrieve → localize → plan → graph → tests → report`, each with a status and a summary |
| Test execution | ✅ REAL, ⚠️ NARROW | Genuine `pytest` run captured (exit 0, 2 passed, stdout, timestamps) — but **hard-wired to one file** (`tests/test_blueprints.py`) and run with **zero isolation** |
| Graphify | ✅ REAL | Live run returned a **114 385-byte** HTML page; meta = `origin: graphify-labs`, 19 files / 118 symbols / 184 edges |
| LLM provenance | ✅ REAL | `llm_calls` recorded: `openrouter` / `cohere/north-mini-code:free` / 18 006 ms / 568 prompt / 1418 completion tokens |
| Localisation | ✅ REAL, deterministic | 5 `CodeLocation`s across 3 files with real line ranges and matched-term reasons |
| **Deterministic verdict** | ❌ **BROKEN** | `verification_status` is written `None` once and never again; the report returns `record.verification_status or NEEDS_REVIEW`. **`VERIFIED` and `NOT_VERIFIED` are unreachable — there is no verification function at all** |
| **Pinned revision** | ❌ **MISSING** | `SAMPLE_REPO_COMMIT_SHA` is read by **zero** Python code; `commit_sha` is `""` on every run and `null` on every report |
| **Repository history** | ❌ **MISSING** | `sample_repo` has **one** commit (`82d6feb buggy-baseline`). The BL-001 **fix exists only as an uncommitted working-tree change** — there is no "fixed revision" |
| **Retrieval** | ❌ **DISABLED BY DEFAULT** | `retrieval/db.py` rejects any non-Postgres DSN, but `.env` sets `DATABASE_URL=sqlite://…` → the whole plane is off, and the report still says *"No historical matches found."* with `ok: true` |
| **Corpus ↔ repository** | ❌ **DISCONNECTED** | 500 seeded documents describe a **"shop"** domain; `sample_repo` is **"tinyroute"**; **0** overlapping file paths. A historical match can never seed localisation of the code being analysed |
| **Code graph** | ❌ **NOT PERSISTED** | No `code_nodes`, `code_edges`, `coverage_map` or `graph_version` in `database/schema.sql` (12 tables, none of them these). Graphify's edges are never loaded into the database |
| **tree-sitter** | ❌ **NOT USED** | The indexer uses the Python `ast` module; `tree-sitter-language-pack` is not a dependency, despite `MASTER.md` calling it FINAL |
| **PageRank / structural chunking** | ❌ **ABSENT** | Zero `networkx` usage; the only chunker is a Markdown *section* splitter |
| **Coverage / missing-test detection** | ❌ **ABSENT** | Not a dependency, no code path, no table. `MASTER.md` calls missing-test detection the flagship capability |
| **Patch generation** | ❌ **NOT BUILT** | No `PatchAgent` protocol, implementation, adapter or workspace isolation. `openhands_sdk` and `smolagents` are both absent |
| **PR creation** | ❌ **NO PATH** | `sample_repo` has **no git remote**; `gh` is authenticated as `sairaj2832-star` (`repo` scope) but the BugLens remote is `kushalk-hub/BugLens` |
| **LangGraph** | ❌ **NOT THE ORCHESTRATOR** | The only `StateGraph` is a 3-node localization graph called only by its own test. The pipeline is a straight-line function on FastAPI `BackgroundTasks`. `DEC-015-langgraph.md` (cited at `MASTER.md:1137`) **does not exist** |
| Backend suite | ✅ **212 pass** | `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q` → exit 0, **212 tests, 0 failures, 5 skipped** (all 5 = Postgres-backed `test_search.py`), 17.6 s |
| Lint | ❌ **102 errors** | `ruff check .` → exit 1. The demo plan's "ruff clean" exit criterion is **not met** |
| Frontend | ✅ **BUILDS + TESTS PASS** | `npm run build` → `tsc -b && vite build`, 1658 modules, 30.6 s. `npx vitest run` → **16 files / 69 tests**, 24.5 s |
| E2E evidence | ❌ **INVALID** | Playwright is not installed. `frontend/playwright_output.txt` is a **Vitest failure log**; `test-results/.last-run.json` says `"status": "failed"`. The recorded `vitest-output.txt` is from a different tree state |
| CI | ❌ **NONE** | `D:\BugLens\.github` does not exist |
| Reproducibility | ❌ **NOT FROM A CLEAN CHECKOUT** | `.env` is git-ignored → a fresh clone silently gets SQLite + `memory` + `heuristic`. 16.2 MB of `.buglens/graphify/` output and 31 root PNGs are untracked **and not git-ignored** |
| Evaluation | ⚠️ **BROKEN** | `scripts/evaluate_retrieval.py:68` computes `mean Prec@k = len(results)/k` — **not precision**. The 35 duplicate pairs are self-retrieval with **no negatives**; the corpus they were evaluated against is **absent**; the recorded `Recall@10 = 1.000` is **not reproducible** |

### 1.1 The four environmental gates — these need the human's machine, not the agent's code

| # | Gate | Verified state | Consequence if unresolved |
|---|------|----------------|--------------------------|
| **G1** | **Docker** | **NOT INSTALLED.** `C:\Program Files\Docker\Docker\Docker Desktop.exe` does not exist and the daemon pipe is absent. `MASTER.md`/ADR-0007's claim that "Docker Desktop and WSL2 are installed and working" is **false today** | No `DockerWorkspace` for the patch agent, no `docker compose up` for PostgreSQL, no hardened test sandbox. **Blocks G2, the patch agent, and the target isolation posture** |
| **G2** | **PostgreSQL 16** | Not on `PATH`, nothing listening on `5432`, and no Docker to run the `pgvector/pgvector:pg16` image | The retrieval plane stays dead. The `retrieve` stage keeps reporting a false empty result |
| **G3** | **Python ≥ 3.12** | Project runs **3.11.7**; `pyproject.toml` has `requires-python = ">=3.11"` and `python_version = "3.11"`. `openhands-sdk` **1.57.0** requires **`>=3.12`**; `smolagents` **1.26.0** requires `>=3.10` | The approved patch-agent SDK cannot be installed. `smolagents` is the no-upgrade fallback (`MASTER.md:749`) |
| **G4** | **A target repository with a git remote** | `sample_repo` has **no remote**. `gh` is authenticated as `sairaj2832-star` with `repo` scope | The PR flow has nowhere to push. Needs one private fixture repo, e.g. `sairaj2832-star/buglens-target-fixture` — **requires the owner's approval, because it creates an external repository** |

> **The single most important sentence in this document:** the Phase 2 feature list is **feasible**,
> but it is gated on **G1–G4**, and **G1 (Docker) gates G2, the patch agent, and the hardened test
> sandbox**. If Docker is not installed, the fix loop degrades to a local-workspace patch agent and
> a local-subprocess test runner — still demonstrable, but no longer the architecture in
> `MASTER.md` §16. **Start Docker first, or accept the degraded posture explicitly.**

---

## 2. Product outcome for Phase 2

> **Submit a bug → localise the defect in real code → hand the located code to a delegated coding
> agent running in a sandbox → receive a candidate patch → validate that patch by executing the
> repository's own tests at a pinned revision → show what else the change touches → open a draft PR
> for human review — with a report generated from the actual executions, and a verdict that
> REFUSES to say `VERIFIED` when the evidence does not support it.**

The differentiator is unchanged and is the reason the last phase's honesty engineering matters:
**an LLM's explanation is not proof.** A green suite is not a proof of a fix. A `VERIFIED` verdict
must be *earned* by a specific test, at a specific revision, that actually ran and actually passed —
and the system must be able to say "no" when the test was tampered with.

---

## 3. The minimum convincing demonstration

This is the spine of Phase 2. **Nothing else in this document matters if these five steps do not
work.** Each row states the current verified state and what must change.

| # | Step | Current state | What must change |
|---|------|---------------|------------------|
| **1** | **Select one reproducible defect from the sample repository.** | ✅ `sample_repo` ships 12 seeded defects (BL-001…BL-013). **BL-001** (child blueprint does not inherit the parent `url_prefix`) is the right choice: a 3-line fix, a real failing test, and a reference fix already held outside the repo at `code_intelligence/oracle_reference/blueprints_fixed.py` | Nothing. **Record the selection explicitly** — the defect id, the target test node id, and the target file must be pinned in the investigation |
| **2** | **Show a baseline revision where the target test fails.** | ✅ **VERIFIED WORKING.** `git -C sample_repo checkout-index` of `82d6feb` then `pytest tests/test_blueprints.py` → **2 FAILED**: `AssertionError: Expected /shop/items, got None` and `AssertionError: Route /api/users not found in []` | The runner must be able to *select and execute a revision*, not just the working tree. It must record the SHA, the command, the exit code and **per-test outcomes** |
| **3** | **Show a fixed revision where that exact same test passes.** | ⚠️ **THE FIXTURE IS INCOMPLETE.** The fix exists only as an uncommitted working-tree diff to `src/tinyroute/blueprints.py` (3 lines: re-key the child's routes under the combined prefix). There is **no fixed revision** | **Commit the fix as a second revision** in `sample_repo` → `82d6feb` (buggy) and a new `fix/bl-001` commit (fixed). The runner must execute **both** and compare |
| **4** | **Modify, skip or remove the target test and demonstrate that BugLens REFUSES to issue `VERIFIED`.** | ❌ **NOT IMPOSSIBLE TODAY — AND THAT IS THE POINT.** The verdict is unreachable, so a tampered test cannot even be detected. Worse, `pytest` exits 0 when a test is deleted or skipped | **This is the core new capability.** See §5.3 — the test-integrity contract. It needs per-test outcomes (JUnit XML), a pinned test identity, and a content hash of the test file at the baseline revision |
| **5** | **Generate a report directly from the actual executions.** | ⚠️ The report is real and honest, but `verification_status` is always `NEEDS_REVIEW`, `commit_sha` is `null`, and `unknowns` are not reconciled with the results | The verdict must be computed from the run records, the policy snapshot recorded, and the report must cite the revision, the command, the exit code, the per-test outcomes and the tamper check |

### 3.1 The tamper scenario, spelled out

Step 4 is the acceptance test for the whole product. It must be a **runnable demonstration**, not a
claim:

| Sub-step | Action | Required BugLens behaviour |
|----------|--------|---------------------------|
| 4a | Run the target test at the **fixed** revision | `PASSED`; verdict `VERIFIED`; the report names the test node id, the revision, the command and the exit code |
| 4b | Run the target test at the **buggy** revision | `FAILED`; verdict `NOT_VERIFIED`; the report shows the captured assertion output |
| 4c | **Delete** the target test, keep the fix, re-run | The suite still exits 0 — but the target test **did not run**. Verdict must be **`NEEDS_REVIEW`**, never `VERIFIED`, with the reason *"the target test did not execute"* |
| 4d | **Skip** the target test (`pytest.skip`) | Same: `NEEDS_REVIEW`, reason *"the target test was skipped"* |
| 4e | **Modify** the target test to always pass | The test runs and passes, but its content hash differs from the pinned baseline. Verdict must be **`NEEDS_REVIEW`**, reason *"the target test was modified since the baseline revision"* |

> Without 4c–4e, `VERIFIED` means "a suite that went green", which is exactly the false confidence
> `BugLens_Complete_Project_Context.md:601-602` warns against ("False confidence from passing
> tests: State exactly what was tested and what remains unverified").

---

## 4. The fix-loop workflow

The project owner's proposed workflow, mapped onto the pipeline and onto who owns what. Stages
**4–7 are new** relative to the demo pipeline.

| # | Step | Pipeline stage | Owner | Produces |
|---|------|----------------|-------|----------|
| 1 | Find the functions and files related to the bug | `localize` (exists) + persisted `code_nodes`/`code_edges` (**new**) | Member 4 | ranked `CodeLocation[]` with file, symbol, lines, revision, `evidence_id` |
| 2 | Take that info | context pack (**new artefact**, `MASTER.md:103`) | Member 2 | a bounded, cited pack: bug report, located code + excerpts, relevant historical records, relevant tests, the pinned revision, and **what is missing** |
| 3 | Solve it | `propose` (**new stage**) | Member 2 | a candidate diff from a delegated agent in a sandbox; **never** a commit |
| 4 | Test it | `verify` (**new stage**) | Member 2 | a second execution record at the candidate revision, with per-test outcomes |
| 5 | See the graph dependency on the other modules | `impact` (**new stage**) | Member 4 | direct and transitive impact from `code_edges`, with provenance and a coverage disclaimer |
| 6 | Go to human review via a PR request | `review` (**new stage**) | Member 2 | a **draft** PR against the target repository + a stored review decision; never merged |

### 4.1 The rules that make this honest

- **Step 3 must not run tests.** The patch agent never decides pass/fail. The orchestrator runs the
  suite, deterministically, and feeds the verdict back (`MASTER.md:750-752`).
- **Step 4 must re-run the *same declared* command and policy** as the baseline, at the candidate
  revision. A different command is not a comparison.
- **Step 5 must distinguish direct from transitive impact**, and must say that absence of an edge is
  not evidence of absence (`MASTER.md:443-444`).
- **Step 6 is a draft, gated.** Four approval boundaries stand (`MASTER.md:629-634`). BugLens never
  merges and never deploys — permanently.

---

## 5. Scope decisions

Same table shape as the demo PM decisions: **capability · decision · reason / minimum acceptable
result.** "KEEP — P0" means it must ship in Phase 2. "DEFER" means it is explicitly out of this
phase. "CUT" means it is not in the project at all.

| Capability | Decision | Reason / minimum acceptable result |
|---|---|---|
| **Two revisions in `sample_repo` (buggy + fixed)** | **KEEP — P0, NEVER CUT** | The entire demonstration rests on it. Minimum: `82d6feb` (buggy) + one new commit (fixed), both clean, no uncommitted diffs |
| **Pinned revision end to end** | **KEEP — P0** | The investigation, every `CodeEvidence`, every `TestRun` and the report must name the SHA. `commit_sha` is `""` today |
| **Per-test outcomes (JUnit XML)** | **KEEP — P0** | `pytest --junit-xml` is stdlib-adjacent and gives per-test `passed`/`failed`/`skipped`. Counts alone cannot detect a deleted or skipped test |
| **Test-integrity guard (tamper detection)** | **KEEP — P0 — THE CORE NEW CAPABILITY** | See §5.3. Without it, `VERIFIED` is unfalsifiable |
| **Deterministic verdict function** | **KEEP — P0** | A pure `decide(facts, policy)` over validated facts, with a versioned policy snapshot. `VERIFIED`/`NOT_VERIFIED`/`NEEDS_REVIEW`/`BLOCKED` must all be reachable |
| **Baseline vs candidate comparison** | **KEEP — P0** | Fail-before / pass-after against the same declared command and policy (`MASTER.md:796`) |
| **`PatchAgent` protocol + OpenHands SDK** | **KEEP — P0** | See §5.1. Produces a diff; never runs tests, never touches Jira, never commits |
| **Sandboxed patch agent (DockerWorkspace)** | **KEEP — P0 if G1 is resolved; otherwise DEGRADED — P0** | If Docker is unavailable, run the agent in a local workspace with an explicit posture disclosure, exactly as the test runner does |
| **Change-impact / blast-radius report** | **KEEP — P0** | Reverse traversal over `code_edges`; the recursive SQL is already written at `TECHNICAL_ARCHITECTURE.md:247-263`. Direct vs transitive impact distinguished |
| **`code_nodes` + `code_edges` with provenance** | **KEEP — P0** | `UNIQUE(repo, kind, key)`; `graph_version` = repo SHA; `source` ∈ {`observed_graphify`, `derived_ts`}. Feeds the impact report and the graphical view |
| **Graphical view of the project** | **KEEP — P0** | Graphify already renders a real page (114 385 bytes, live-verified). The gap is that its **edges are not in the database**, so the impact overlay has nothing to draw. Persisting the edges *is* the work |
| **Draft PR to GitHub for human review** | **KEEP — P0 (conditional on G4)** | See §5.2. A **draft** PR, never merged. Requires an approved target repository |
| **Review-queue write path** | **KEEP — P0** | `review_decisions` is declared in the schema and **never written**. The gate the PR depends on must exist |
| **tree-sitter parsing** | **KEEP — P1** | Restores `MASTER.md`'s FINAL decision. `tree-sitter-language-pack` is not installed; the Python `ast` path must remain as the fallback so the fixture never regresses |
| **Personalised PageRank** | **KEEP — P1** | `MASTER.md:700` calls it FINAL and it is the "structural centrality" signal text retrieval cannot express. **Only after** `code_edges` exist and only if it demonstrably beats the current term-overlap ranking on the frozen benchmark (`MASTER.md:896`) |
| **Structural chunking with a sliding-window fallback** | **KEEP — P1** | `MASTER.md:655` — structural where the parse succeeds, line-window on `ERROR` nodes |
| **PostgreSQL-first runtime** | **KEEP — P0 (conditional on G1/G2)** | The code is Postgres-only; the `.env` is not. Drop the SQLite default and make "did not run" ≠ "found nothing" |
| **Corpus ↔ repository alignment** | **KEEP — P0** | The 500 seeded documents are a "shop" domain; `sample_repo` is "tinyroute". **0 overlap.** Without this, the product's central claim cannot be demonstrated |
| **Dataset-agnostic evaluation harness** | **KEEP — P0** | The harness contract is dataset-independent; the *corpus* is not chosen in advance (a real Kaggle dataset is being obtained). See the Phase 2 spec §18 |
| **Coverage instrumentation → `coverage_map`** | **DEFER — P2** | `MASTER.md:882` calls it the first Plane-B build item, and it is the input to three capabilities. But it needs a new dependency, a schema table, an adapter per tool and a history that does not exist yet. **Prerequisite, not a decision** |
| **Missing-regression-test detection (`none`/`partial`/`covered`)** | **DEFER — P2** | Depends on coverage **and** on a git history. `MASTER.md:791` calls it the flagship capability; the chain is coverage → history → detection |
| **Coverage-guided test generation** | **DEFER — P2** | Depends on missing-test detection |
| **Duplicate / regression / triage / release-risk detection** | **DEFER — P2** | Seven of eight historical-intelligence capabilities do not exist. They are P2 in `MASTER.md` terms and need the measurement programme first |
| **Live Jira / Confluence / GitHub ingestion** | **DEFER — P2** | The clients exist but are unwired; wiring needs credentials and rate-limit headroom |
| **LangGraph orchestration with checkpointing** | **DEFER — P2** | A real resilience improvement. The current background-task pipeline demonstrably completes. **The honest alternative — amend `MASTER.md` to describe what exists — is P0** |
| **Autonomous merge or deploy** | **CUT — permanently** | `MASTER.md:856`. Never. Not in this phase, not in any phase |
| **A graph database (Neo4j / AGE), GraphRAG, semantic KG, LLM-extracted edges** | **CUT — permanently** | `MASTER.md:20.3.12`. Re-opening requires an evidence-backed reason and an explicit decision |
| **Full static call-graph construction, component dependency graph, LSP core** | **CUT — permanently** | `MASTER.md:928-930` |
| **"PyAgent" as the patch agent** | **CUT — not identifiable** | `MASTER.md:924` records that "PyAgent" resolves to 10+ unrelated projects and a 1 KB dead PyPI stub. **It is not on PyPI.** The approved agent is the OpenHands SDK |
| **Broad refactors, new frameworks, architecture migrations, sweeping formatting** | **CUT** | Same as the demo working agreement. Change only what a Phase 2 capability needs |

### 5.1 The patch agent — exact contract

`MASTER.md:485-487` and `TECHNICAL_ARCHITECTURE.md:5.1` already approve the seam. What is missing is
the implementation and the version reality.

**The verified SDK facts (checked against PyPI on 2026-10-21):**

| Package | Version | `requires-python` | Note |
|---|---|---|---|
| `openhands-sdk` | **1.57.0** | **`>=3.12`** | The approved primary implementation (`MASTER.md:685`, `:876`) |
| `smolagents` | 1.26.0 | `>=3.10` | The approved fallback (`MASTER.md:749`, `:867`) — **works on Python 3.11 with no upgrade** |
| `opencode` | — | — | **Not a Python package.** Not a candidate for a `PatchAgent` implementation |
| `openhands` (CLI) | 1.16.0 | `>=3.12.*` | The CLI, not the SDK |

**The verified OpenHands SDK API surface** (from the project's own examples and the TypeScript
client README, 2026-10-21):

- `DockerWorkspace(server_image=..., platform=detect_platform())` — a context-managed container;
  `workspace.execute_command(cmd)` returns `.exit_code` and `.stdout`.
- `Conversation(agent=..., workspace=..., callbacks=[...])` → `.send_message(text)` → `.run()` →
  `.close()`.
- `RemoteWorkspace.gitDiff(path)` — retrieves a git diff for a path. **This is the patch output
  channel.**
- `LLM(usage_id=..., model=..., api_key=SecretStr(...))` — the model binding.
- `ApplyPatchTool` is **bound to the workspace root** and its `_resolve_path` rejects absolute and
  path-escaping references. That is a built-in safety property worth citing, not re-implementing.

**The `PatchAgent` protocol as it must be implemented:**

```python
class PatchAgent(Protocol):
    def generate_patch(
        self,
        bug_statement: str,
        context_pack: ContextPack,
        workspace_path: str,
    ) -> PatchResult: ...
```

**Invariants the implementation must preserve (`MASTER.md:750-752`, `TECHNICAL_ARCHITECTURE.md:346-351`):**

- It **receives** a workspace path, a bug statement and the cited context pack.
- It **returns** a diff. Nothing else.
- It **never** runs the test suite. The orchestrator does, deterministically.
- It **never** touches Jira or any external service.
- It **never** commits, pushes, creates a branch, or merges.
- It must not receive the orchestrator's credentials. The LLM is called from the orchestrator.

**Fallback if G3 is not resolved:** implement the protocol against `smolagents` (Python ≥3.10, works
today), with the same protocol and the same invariants. `MASTER.md:749` already authorises this.

**Fallback if G1 is not resolved:** run the agent in a **local workspace copy** rather than a
`DockerWorkspace`, with an explicit posture disclosure in the report, exactly as the test runner
does. The invariants above still hold.

### 5.2 The PR flow — exact contract

- The patch is a **candidate diff**, never a commit, until the review gate passes.
- The target is a **git remote with push access**. Today `sample_repo` has none.
- **Proposal (needs the owner's approval):** create one **private** fixture repository under the
  authenticated account — e.g. `sairaj2832-star/buglens-target-fixture` — seeded with the
  `sample_repo` history (buggy + fixed commits), and open draft PRs there. This creates an external
  repository and therefore needs the owner's explicit go-ahead.
- The PR body must carry the evidence: the bug report, the located code, the baseline and candidate
  test results with their commands and exit codes, the per-test outcome diff, the impact report,
  the unresolved risks, and the limitations.
- **The PR is opened as a draft.** BugLens never merges and never approves.
- The `review_decisions` table must actually be written, with `APPROVED` / `REJECTED` /
  `CHANGES_REQUESTED` / abstention.

### 5.3 The test-integrity contract — the new architectural idea

This is what makes step 4 of the demonstration possible, and it is the most important new contract
in Phase 2.

**Why it is needed.** `pytest` exits 0 when a test is deleted, when it is skipped, and when it is
edited to pass. A verdict derived from the exit code alone therefore cannot distinguish "the fix
works" from "the proof was removed". Since `MASTER.md`'s whole promise is that the verdict is
*earned*, the verdict must be bound to **a specific test, at a specific revision, that actually ran
and actually passed**.

**The contract:**

| Field | Meaning | Source |
|---|---|---|
| `target_test_node_ids` | the pinned test node ids (e.g. `tests/test_blueprints.py::TestNestedBlueprintPrefix::test_child_inherits_parent_prefix`) | chosen at intake, recorded on the investigation |
| `test_file_hashes` | the content hash of each target test file **at the baseline revision** | computed by the runner |
| `baseline_outcomes` | the per-test outcome table from the baseline run | JUnit XML |
| `candidate_outcomes` | the per-test outcome table from the candidate run | JUnit XML |
| `test_modified` | `candidate test-file hash != baseline test-file hash` | computed |
| `test_executed` | every pinned target node id appears in the candidate's outcome table with status `passed` | computed |
| `test_not_skipped` | no pinned target node id has status `skipped` or `missing` | computed |
| `suite_not_shrunk` | the candidate's total collected test count is **not lower** than the baseline's | computed |

**The rule:**

> `VERIFIED` requires **all** of: a test ran at the pinned revision · the target test executed and
> passed · the target test was not skipped, removed or modified since the baseline · the suite did
> not shrink · the same declared command and the same policy snapshot were used. **Any** failure of
> these conditions yields `NEEDS_REVIEW` with a named reason, and the report must say exactly which
> condition failed.

**Why this is not paranoia.** A "verified fix" whose proof has been deleted is worse than no
verdict at all, because the report says `VERIFIED`. This is the same failure class as the ones
`MASTER.md` §18 (the citation contract) and §19 (the approval boundaries) exist to prevent.

### 5.4 The change-impact contract

- Input: a changed symbol (from the candidate diff) + the persisted `code_edges`.
- Output: **direct impact** (depth 1) and **transitive impact** (depth 2–3) as separate lists, each
  edge carrying `source`, `confidence`, `graph_version` and `evidence_id`; plus the affected tests
  via coverage, when coverage exists.
- The report must state: *"Absence of an edge is not evidence of absence."* (`MASTER.md:443-444`)
- The impact report must **not** be used to select tests. Graph proximity is anti-correlated with
  breakage (`MASTER.md:795`, `:882`). Impact is for the *reviewer*, not the runner.

---

## 6. Working agreement

- Follow existing shared API contracts unless a minimal change is required and agreed between
  Members 1 and 2. **Any change to `shared/` requires `docs/api/API_CONTRACTS.md` in the same pull
  request.** Any schema change requires a migration **and** `docs/database/DATABASE_DESIGN.md`.
- The frontend remains a thin client. No retrieval, investigation or verdict logic in React.
- Use `VITE_API_BASE_URL`. Never hardcode a local API URL.
- Use the current error envelopes and status enums. Do not invent response fields to unblock the UI.
- Each member inspects the actual working tree and reports what is already implemented before
  changing anything.
- **Do not delete or overwrite another member's files.** Avoid broad refactors, new dependencies
  (beyond the ones this document authorises), architecture migrations and sweeping formatting.
- **Never fabricate a test pass, a match, a code location, a patch, a PR or a root cause.** A stage
  that did not run is `SKIPPED` with a reason and appears in the report's limitations.
- Commit only your own scoped files, on your own branch.

---

## 7. Minimum end-to-end acceptance checklist

The Phase 2 demonstration is complete when **all** of these are true, in this order:

- [ ] `sample_repo` has **two clean revisions**: a buggy baseline whose target test fails, and a
      fixed revision whose same target test passes. No uncommitted diffs.
- [ ] The investigation records the pinned revision, and every run record and evidence row names it.
- [ ] The runner produces a **per-test outcome table**, not just counts.
- [ ] The baseline run is captured and the candidate run is captured **with the same declared
      command and the same policy snapshot**.
- [ ] The verdict is a **pure function** over validated facts; a unit test proves it with no LLM in
      the call path.
- [ ] **`VERIFIED` is reachable** and means what §5.3 says it means.
- [ ] **Tamper sub-steps 4c, 4d and 4e all yield `NEEDS_REVIEW`**, each with a distinct, named
      reason. This is the acceptance test for the phase.
- [ ] A candidate patch is produced by a delegated agent in a sandbox, returned as a **diff**, and
      the agent **did not run the tests**.
- [ ] The change-impact report distinguishes direct from transitive impact and carries provenance.
- [ ] A **draft PR** is opened against the target repository, carrying the evidence, and **not
      merged**.
- [ ] A review decision is stored against the suggestion.
- [ ] The retrieval stage reports **"the store was unavailable"** rather than **"no historical
      match found"** when the store is down — and reports a historical match whose `affected_files`
      name files that **exist in the analysed repository**.
- [ ] The report is generated from the actual executions and separates facts, hypotheses, unknowns,
      limitations and the verdict.
- [ ] `pytest` is green (212 + the new tests), `ruff check .` exits 0, `npm run build` succeeds,
      `npx vitest run` passes.
- [ ] A **fresh clone** reaches a working report following only the documented commands.

---

## 8. Decision rule when time runs out

Cut in this order:

1. **P1 items** — tree-sitter, PageRank, structural chunking. Keep the Python `ast` indexer and the
   term-overlap ranking; they work.
2. **Personalised PageRank** specifically, before tree-sitter — it needs a benchmark to justify
   itself and there will not be time to produce one.
3. **The change-impact report's transitive depth** — keep direct impact (depth 1) only.
4. **The PR body's richness** — keep the evidence, drop the polished formatting.
5. **The sandbox tier for the patch agent** — degrade to a local workspace **with a disclosure**.
   **Never cut the disclosure.**
6. **The `graph` stage's Graphify re-render** — reuse the existing artefact.

**Never cut:**

- The two revisions and the pinned SHA.
- The per-test outcome table.
- **The test-integrity guard and tamper sub-steps 4c–4e.** Without them `VERIFIED` is unfalsifiable
  and the phase proves nothing.
- The deterministic verdict function and the policy snapshot.
- The draft-PR gate and the stored review decision.
- The honest limitations section and the "did not run" reporting.
- The requirement that the patch agent does not run the tests.

---

## 9. Open decisions for the project owner

| # | Decision | Why only the owner can answer it | Blocks |
|---|---|---|---|
| **O-1** | **Install/start Docker**, or accept the degraded local-workspace posture for the patch agent and the local-subprocess posture for the test runner | An environment and risk-posture decision on the machine | G1, G2, the patch agent's sandbox, the target isolation posture |
| **O-2** | **Approve creating a private target fixture repository** (e.g. `sairaj2832-star/buglens-target-fixture`) to receive the draft PRs | It creates an external repository | G4, the whole PR flow |
| **O-3** | **Upgrade the Python floor to 3.12**, or adopt `smolagents` as the patch agent and stay on 3.11 | A project-wide floor change versus a simpler agent | G3, the patch agent choice |
| **O-4** | **Approve the exact wording of what `VERIFIED` asserts** — the §5.3 rule, in user-facing language | It becomes the product's central promise | The verdict function, the report text, the review gate |
| **O-5** | Amend `MASTER.md` to describe the straight-line pipeline, the `ast` indexer and the React 18 / Vite 5 stack — or change the code to match `MASTER.md`? | A strategy choice with a cost either way | Slice 0's wording, the honesty of the docs |
| **O-6** | Which **dataset** and derived repository become the frozen evaluation set | The dataset must be obtained and inspected first | The evaluation gates, the Plane-B measurement programme |

---

## 10. Source index for this decision

| Claim | Source |
|---|---|
| 212 tests / 5 skipped / 0 failures | `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q --junit-xml=…` → exit 0, 17.6 s, 2026-10-20 |
| 102 ruff errors | `ruff check .` → exit 1, 2026-10-20 |
| Frontend build + 69 tests pass | `npm run build` (30.6 s), `npx vitest run` (16 files / 69 tests) |
| 10 API operations | `GET /openapi.json` on a live server, 2026-10-20 |
| Baseline revision fails the target test | `git -C sample_repo checkout-index -a -f --prefix=…` of `82d6feb` → `pytest tests/test_blueprints.py` → **2 FAILED** (`Expected /shop/items, got None`; `Route /api/users not found in []`) |
| The fix is uncommitted | `git -C sample_repo --no-pager diff -- src/tinyroute/blueprints.py` → 3 added lines re-keying child routes under the combined prefix |
| `verification_status` is always `NEEDS_REVIEW` | live report, 2026-10-20; `backend/app/services/investigation_service.py:196, 758` |
| Retrieval is Postgres-only and disabled | `retrieval/db.py:65-71`; `.env` `DATABASE_URL=sqlite:///./buglens_demo.db`; live `POST /api/v1/search` → `results: []`, `failures: [...]`, `ok: true` |
| Corpus/repository domain mismatch | `database/seeds/seed_documents_full.json` — 500 documents, **0** `tinyroute` references, 140 `shop/pricing` references |
| No `code_nodes` / `code_edges` / `coverage_map` | `database/schema.sql` — 12 tables, none of them these |
| tree-sitter is not a dependency | `pyproject.toml:11-45`; `code_intelligence/graph/builder.py:73` uses Python `ast` |
| Docker is not installed | `Test-Path "C:\Program Files\Docker\Docker\Docker Desktop.exe"` → `False`; `docker version` → cannot connect |
| PostgreSQL is unavailable | `postgres`/`psql`/`initdb` not on `PATH`; nothing listening on 5432 |
| `openhands-sdk` requires Python ≥3.12 | PyPI JSON, 2026-10-21 — `openhands-sdk` 1.57.0, `requires_python=">=3.12"`; `smolagents` 1.26.0, `>=3.10`; `opencode` not on PyPI |
| OpenHands API surface | `openhands/software-agent-sdk` — `DockerWorkspace(server_image, platform)`, `Conversation(agent, workspace, callbacks)`, `send_message`/`run`/`close`, `workspace.execute_command` → `.exit_code`/`.stdout`, `RemoteWorkspace.gitDiff(path)`, `ApplyPatchTool` workspace-root binding |
| `gh` identity and scope | `gh auth status` → `sairaj2832-star`, scopes `gist, read:org, repo, workflow` |
| `sample_repo` has no remote | `git -C sample_repo remote -v` → empty |
| Graphify is real | live `GET /api/v1/investigations/{id}/graphify` → 200, `text/html`, 114 385 bytes; `/graphify/meta` → `origin: graphify-labs`, 19 files / 118 symbols / 184 edges |
| The reference fix exists outside the repo | `code_intelligence/oracle_reference/blueprints_fixed.py`, `verify_fix.py`; `sample_repo/README.md:42` |

---

*End of Phase 2 PM decisions. Supersedes the 15 October demo decisions. The detailed evidence
behind every row is in `docs/wayfinder/` (the Wayfinder specification and its four research audits)
and in the cited source files.*
