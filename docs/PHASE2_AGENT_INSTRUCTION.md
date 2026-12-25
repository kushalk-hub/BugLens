# BugLens Phase 2 — Agent Execution Instruction

**For:** the implementation agent (or workers) taking Phase 2.
**Date:** 2026-10-21
**Authority:** [`docs/PHASE2_PM_DECISIONS.md`](PHASE2_PM_DECISIONS.md) (the scope) →
[`docs/MASTER.md`](MASTER.md) (the architecture) →
[`docs/wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md`](wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md)
(the evidence).

> **You are an implementation engineer, not a planner that expands scope.** Act on the frozen scope
> in `PHASE2_PM_DECISIONS.md`. If you believe a decision is wrong, say so **with evidence** and
> propose the change — do not silently re-scope. If you believe something in the spec is
> unimplementable in the time available, implement the nearest honest version and **disclose the
> difference in the report**.

---

## 0. Read this first — the five facts that change everything

1. **The demo phase is closed and the system works.** 212 backend tests pass, the frontend builds,
   69 frontend tests pass, and a live investigation produces a real report. **You are extending a
   working system, not building from scratch.** Do not rewrite what works.

2. **The verdict is currently impossible.** `verification_status` is always `NEEDS_REVIEW`;
   `VERIFIED` and `NOT_VERIFIED` are unreachable and **no verification function exists**. Fixing
   this is the heart of Phase 2.

3. **Nothing is pinned to a revision.** `commit_sha` is `""` on every run. Meanwhile `sample_repo`
   has **one** commit and the BL-001 **fix exists only as an uncommitted working-tree diff**. Two
   clean revisions are the foundation of everything else.

4. **Docker is NOT installed on this machine** (verified 2026-10-21), and neither is PostgreSQL.
   The approved patch-agent SDK (`openhands-sdk` 1.57.0) requires **Python ≥3.12** while this
   project is on **3.11.7**; `smolagents` 1.26.0 requires only ≥3.10. **These are owner decisions
   (PM O-1, O-3) — do not silently pick one.** Implement against the `PatchAgent` protocol so
   either backend fits, and degrade with a disclosure.

5. **The corpus and the repository describe different applications.** 500 seeded documents are a
   "shop" domain; `sample_repo` is "tinyroute"; **zero** overlapping file paths. Until that is
   fixed, the product's central claim cannot be demonstrated.

---

## 1. The demonstration you are building toward

Everything is subordinate to this. Full specification:
`docs/PHASE2_PM_DECISIONS.md` §3.

| # | Step | Success looks like |
|---|------|--------------------|
| 1 | Select one reproducible defect | **BL-001** — child blueprint does not inherit the parent `url_prefix`. 3-line fix, real failing test, reference fix at `code_intelligence/oracle_reference/blueprints_fixed.py` |
| 2 | Baseline revision where the target test **fails** | `pytest tests/test_blueprints.py` at `82d6feb` → **2 FAILED**. **Already verified working** |
| 3 | Fixed revision where the **same** test passes | Commit the fix as a second revision in `sample_repo`. **Does not exist yet** |
| 4 | Modify / skip / remove the target test → BugLens **refuses** `VERIFIED` | All three tamper cases yield `NEEDS_REVIEW` with a *distinct, named* reason. **This is the acceptance test for the phase** |
| 5 | A report generated directly from the actual executions | Facts, hypotheses, unknowns, limitations, per-test outcomes, the revision, the command, the exit code, and the verdict — all from real records |

**Step 4 is why this phase matters.** Without it, `VERIFIED` means "a suite that went green", which
is the false confidence the whole product exists to avoid.

---

## 2. Work order

The slices below are **dependency-ordered**, not calendar-ordered. Do not start a slice whose
prerequisite is not green.

```
Slice 0  Documentation truth + lint + repo hygiene        (no dependencies)   ← do this first
   │
Slice 1  Two revisions + pinned SHA                       (Slice 0)
   │
   ├──► Slice 2  Honest retrieval (Postgres-first)        (Slice 1)
   │        │
   │        └──► Slice 3  Corpus ↔ repository alignment  (Slice 2)
   │
   ├──► Slice 4  Per-test outcomes + test-integrity guard (Slice 1)   ← the core
   │        │
   │        └──► Slice 5  Deterministic verdict + policy  (Slice 4)
   │                 │
   │                 └──► Slice 6  Baseline ↔ candidate  (Slice 5)
   │
   ├──► Slice 7  PatchAgent + sandboxed agent             (Slice 5)
   │        │
   │        └──► Slice 8  Change impact + graphical view  (Slice 7)
   │                 │
   │                 └──► Slice 9  Draft PR + review queue (Slice 8)
   │
   └──► Slice 10 Dataset-agnostic evaluation harness      (Slice 2)  ── parallel
            │
            └──► Slice 11 Reproducible cold start + CI    (all of the above)
```

**Slice 0 first.** It is cheap, and it stops the next agent repeating the audit that produced this
instruction. `docs/MASTER.md` has already been updated for the status and scope sections — what
remains is the stale `AGENTS.md` / `retrieval/README.md` runtime text, the `ruff` errors, and the
16.2 MB of untracked Graphify output.

**Slice 4 and Slice 5 are the critical path.** If you can only do two things, do those. Everything
else in the phase is a demonstration of them.

---

## 3. Slice-by-slice instructions

### Slice 0 — Documentation truth, lint, hygiene

**Do**
- Update `AGENTS.md` and `retrieval/README.md` to cite **ADR-0007** (PostgreSQL-first) instead of
  the SQLite + FTS5 runtime. Both currently describe a runtime that no longer exists in code.
- Bring `ruff check .` from **102 errors to 0**. Most are auto-fixable (`--fix` clears 38); the
  rest are 51 `E501` long lines, 14 unused imports, and 6 `E902` non-UTF-8 files under
  `buglens_bug_corpus/scripts/`. Fix the real ones by hand; **do not** mass-reformat another
  member's files without a reason.
- Fix the two genuine defects ruff found in product code:
  `backend/app/services/investigation_service.py:718` (`B904` — `raise ... from err`) and
  `backend/app/services/graphify_render.py:25` (`E731` — a lambda assigned to a name).
- Add to `.gitignore`: `.buglens/`, `artifacts/`, `*.png`, `frontend/test-results/`,
  `frontend/vitest-output.txt`, `frontend/playwright_output.txt`, `.playwright-mcp/`.
- Delete the **invalid** recorded test artefacts: `frontend/playwright_output.txt` is a Vitest
  failure log, not E2E output, and `frontend/test-results/.last-run.json` says `"status": "failed"`.
  Anyone citing them is citing a failure as if it were a pass. `frontend/vitest-output.txt` is
  from a different tree state — delete it too.
- Move the untracked scratch script `move_hist.py` out of the repository root.

**Do not** rewrite `docs/MASTER.md` — the status (§8) and scope (§9, §14, §20.3.5, §20.3.6, §24)
sections are already updated for Phase 2.

**Done when:** `ruff check .` exits 0; `git status` shows no untracked build output; the
canonical documents' runtime claims match the code.

---

### Slice 1 — Two revisions and a pinned SHA

**Do**
- Commit the BL-001 fix in `sample_repo` as a **second revision**, so `sample_repo` has:
  - `82d6feb` — the buggy baseline (already exists)
  - a new commit on a `fix/bl-001` branch — the fixed revision
  - **no uncommitted diffs at all**. Right now `src/tinyroute/app.py` and
    `src/tinyroute/blueprints.py` are modified and uncommitted; the fix lives only in the working
    tree. Check in the real fix.
- Resolve the repository SHA **server-side** at intake and store it. `SAMPLE_REPO_COMMIT_SHA` is
  currently read by **zero** Python code, and `commit_sha` is `""` on every `TestRun` and `null` on
  every report.
- Change `TestRun.commit_sha` handling so it is never `""`. It is a required `str`
  (`shared/api_contracts/models.py:209`) populated with an empty string — a required field that
  means "unknown" is a contract bug. Either make it `str | None` or guarantee it is populated.
- Add `commit_sha` to `CodeLocation` and populate it.
- Add a check that the analysed working tree matches the pinned SHA, and **surface a warning** when
  it does not.

**Interfaces other slices rely on**

```python
# code_intelligence/repository/resolve.py  (new)
def resolve_revision(repo_path: str) -> str:
    """Return the git SHA of the pinned revision of the repository at repo_path.
    Raises BugLensError if the path is not a git repository or has no commits."""
```

**Done when:** a live run's `TestRun.commit_sha` equals the repository HEAD; the report's
`commit_sha` is non-null; `git -C sample_repo status --short` is empty.

---

### Slice 2 — Honest retrieval

**Do**
- Point the default configuration at PostgreSQL. The code is **Postgres-only**
  (`retrieval/db.py:65-71` raises on any non-Postgres DSN) but `.env` sets
  `DATABASE_URL=sqlite:///./buglens_demo.db`, so the whole plane is off.
- Add a distinct **"did not run"** state to the retrieval diagnostics. Today a search against an
  unreachable store returns `results: []`, a populated `failures` list **and `ok: true`** — a search
  that never ran is presented as a successful search with zero results.
- Fix the `retrieve` step summary. It currently reads *"No historical matches found."* even when
  the store was unreachable. It must be derived from the diagnostics, not from the result count.
- Fix the **RRF weight misalignment**: `retrieval/hybrid_search/search.py:341-352` pairs rankings
  positionally while `:265-287` appends no ranking on exception, so a failed stage silently
  misweights the fusion.
- Make the 5 skipped `retrieval/tests/test_search.py` tests pass with 0 skips. They need a
  PostgreSQL DSN.

**Blocked on Docker/Postgres.** If PostgreSQL is unavailable, still implement the "did not run" vs
"found nothing" distinction and the summary fix — those are the honesty-critical parts and they are
testable without a database.

**Done when:** with Postgres live, the 5 DB tests pass with 0 skips; with the store unreachable, the
API response and the report both say the retrievers did not run.

---

### Slice 3 — Corpus ↔ repository alignment

**Do**
- Make the seed corpus reference files that **exist in the analysed repository**. Today
  `database/seeds/seed_documents_full.json` has 500 documents describing a "shop" domain
  (`shop/pricing.py`, `shop/orders.py`, …) with **zero** `tinyroute` references, while
  `sample_repo` is "tinyroute". A historical match can therefore never seed localisation of the
  code being analysed.
- Restore the fixture's documented provenance files. `sample_repo/README.md:13,35,38` references
  `inputs/history/historical_records.jsonl`, `inputs/source_manifest.json`,
  `reports/baseline_commit.md` and `scripts/verify_fix.py` — **all of them are missing**
  (`inputs/issues/`, `inputs/history/` and `scripts/` are empty directories).
- Link the synthetic bugs to the upstream `pallets/flask` records. BL-001 ↔ FLASK-4935 is already
  documented at `sample_repo/README.md:15`, and `buglens_bug_corpus/data/bugs_clean.jsonl` holds
  72 real records with fix SHAs, changed files, changed symbols and regression-test files.

**Done when:** a submitted bug about `register_blueprint` returns a historical match whose
`affected_files` name a path that exists in `sample_repo` — **acceptance Case A passes**.

---

### Slice 4 — Per-test outcomes and the test-integrity guard ★

**This is the core capability. Do it properly.**

**Do**
- Capture **per-test outcomes**, not just counts. `pytest --junit-xml` gives per-test
  `passed`/`failed`/`skipped`/`missing` plus the classname and name, which is what the guard needs.
  Counts alone cannot detect a deleted or skipped test.
- Record a **content hash of each target test file** at the revision being run.
- Implement the guard. Full contract: `docs/PHASE2_PM_DECISIONS.md` §5.3. In short, `VERIFIED`
  requires: a test ran at the pinned revision · the target test executed and passed · the target
  test was not skipped, removed or modified since the baseline · the suite did not shrink · the
  same declared command and policy were used. **Any** failure → `NEEDS_REVIEW` with a named reason.
- Extend the runner so it can **select a revision**, not just run the working tree. It must be able
  to execute the buggy revision and the fixed revision and compare.
- Keep the exit-code classification honest. Today exit 0 → `PASSED` and *everything else* →
  `FAILED`, so a missing dependency looks like a test failure. Use the table in
  `docs/wayfinder/BUGLENS_NEXT_PHASE_WAYFINDER.md` §11.3: exit 2 / exit 5 → `INCONCLUSIVE`;
  timeout → `INCONCLUSIVE`; missing dependency → `INCONCLUSIVE`; sandbox failure → `BLOCKED`.

**Interfaces other slices rely on**

```python
# code_intelligence/test_runner/runner.py
@dataclass(frozen=True)
class TestOutcomeRecord:
    """Per-test outcome, parsed from the runner's own report format."""
    node_id: str            # "path::Class::test_name"
    status: str             # "passed" | "failed" | "skipped" | "missing" | "error"
    duration_s: float | None
    message: str | None

@dataclass(frozen=True)
class RunResult:
    command: str
    commit_sha: str
    exit_code: int | None
    timed_out: bool
    outcomes: list[TestOutcomeRecord]
    collected_count: int
    stdout: str
    stderr: str
    error: str | None
    started_at: datetime
    finished_at: datetime
    test_file_hashes: dict[str, str]   # relative path -> content hash at this revision
```

**Done when:** the tamper demonstration runs end to end — deleting, skipping and modifying the
target test each yields `NEEDS_REVIEW` with a **distinct** reason, and a genuine fixed-vs-buggy
comparison yields `VERIFIED` / `NOT_VERIFIED`.

---

### Slice 5 — The deterministic verdict and the policy snapshot

**Do**
- Write a **pure** `decide(facts, policy) -> (VerificationStatus, list[Reason])`. No model call.
  The `verify` node must be unit-testable with no LLM in the call path.
- Make `VERIFIED`, `NOT_VERIFIED`, `NEEDS_REVIEW` and `BLOCKED` all reachable. Today
  `verification_status` is written `None` once and never again, and the report returns
  `record.verification_status or NEEDS_REVIEW` — which is why `VERIFIED` cannot occur.
- Persist a **policy snapshot** and record it. `policy_version` is the hard-coded string `"v1"`
  (`shared/api_contracts/models.py:321`); the thresholds live in configuration with no snapshot, so
  a verdict cannot be re-derived later. The snapshot must capture the thresholds and the decision
  rules that produced the verdict.
- Fix the **watchdog / Graphify timeout inversion**: the watchdog deadline is 300 s
  (`investigation_service.py:322`) but the Graphify CLI's own budget is 300+180 s
  (`code_intelligence/graph/graphify_adapter.py:38-39`), so a healthy-but-slow graph run is marked
  `FAILED`. Either the watchdog rises or the Graphify budget falls.

**The wording of `VERIFIED` is owner-approved (PM O-4).** Until it is approved, use the candidate
in `PHASE2_PM_DECISIONS.md` §5.3 and mark it as provisional in the report.

**Done when:** a unit test over a frozen input set yields a frozen verdict with no LLM in the call
path; a passing run yields `VERIFIED`; a skipped test stage can never yield `VERIFIED`.

---

### Slice 6 — Baseline vs candidate

**Do**
- Run the **same declared command** under the **same policy snapshot** at the baseline revision and
  at the candidate revision, and diff the per-test outcome tables.
- Record both run records on the investigation, with their SHAs, commands, exit codes, outcome
  tables and test-file hashes.
- The comparison is the evidence the verdict rests on. A different command is **not** a
  comparison.

**Done when:** the report shows the two revisions side by side, the per-test outcome diff, and the
verdict derived from it.

---

### Slice 7 — The `PatchAgent` and the sandboxed agent

**Do**
- Implement the `PatchAgent` protocol as specified at `docs/MASTER.md` §20.3.5:

```python
class PatchAgent(Protocol):
    def generate_patch(
        self,
        bug_statement: str,
        context_pack: ContextPack,
        workspace_path: str,
    ) -> PatchResult: ...
```

- **Invariants that must hold, and must be testable:**
  - It **receives** a workspace path, a bug statement and the cited context pack.
  - It **returns** a diff. Nothing else.
  - It **never** runs the test suite. The orchestrator does, deterministically, and feeds the verdict
    back.
  - It **never** touches Jira or any external service.
  - It **never** commits, pushes, creates a branch, or merges.
  - It must not receive the orchestrator's credentials. The LLM is called from the orchestrator.
- **The SDK choice is the owner's (PM O-3).** Implement against the protocol so either fits:
  - `openhands-sdk` 1.57.0 — requires **Python ≥3.12**; the project is on 3.11.7.
    API: `DockerWorkspace(server_image=..., platform=...)` → `Conversation(agent=..., workspace=...,
    callbacks=[...])` → `.send_message(text)` → `.run()` → `.close()`;
    `workspace.execute_command(cmd)` → `.exit_code` / `.stdout`;
    **`RemoteWorkspace.gitDiff(path)` is the patch output channel**;
    `ApplyPatchTool` is bound to the workspace root and rejects absolute and path-escaping
    references — a built-in safety property to cite, not re-implement.
  - `smolagents` 1.26.0 — requires only **≥3.10**, so it works today with no upgrade. Less turnkey:
    you must wire the file-editing tool yourself.
  - **"PyAgent" and "Open Code SDK" are not options.** "PyAgent" is not on PyPI and resolves to
    10+ unrelated projects (`MASTER.md` §20.3.12). `opencode` is not a Python package at all — it is
    the harness *this session runs inside*, not a library BugLens can embed. **Do not try to
    `pip install` either.**
- **Sandbox posture (PM O-1).** If Docker is available, use `DockerWorkspace`. If not, run in a
  **local workspace copy** and **disclose the posture in the report** — exactly as the test runner
  does. Never silently degrade.

**Do not** build a patch generator yourself. `MASTER.md` §20.3.12 rejects it: "Zero differentiation;
an entire product surface (edit formats, diff generation, failure recovery)."

**Done when:** a candidate diff is produced by the delegated agent; the agent provably did not run
the tests; the diff is a diff, not a commit.

---

### Slice 8 — Change impact and the graphical view

**Do**
- Persist `code_nodes` and `code_edges` with provenance: `UNIQUE(repo, kind, key)`,
  `graph_version` = repo SHA, `source` ∈ {`observed_graphify`, `derived_ts`}, `observed_at`,
  `confidence`, `evidence_id`. The schema is already specified at `MASTER.md` §17.
- Load the Graphify edges into the database. `load_graphify_json` currently has **no consumer** —
  the Graphify integration works and renders a real page, but its edges never reach the database.
  **This is the gap.** It also fills one of Graphify's two named gaps (no git SHA recording).
- Implement the change-impact report: reverse traversal over `code_edges`, with **direct** (depth
  1) and **transitive** (depth 2–3) impact as **separate lists**, each edge carrying `source`,
  `confidence`, `graph_version` and `evidence_id`. The recursive SQL is already written at
  `docs/TECHNICAL_ARCHITECTURE.md:247-263`.
- The report must state: *"Absence of an edge is not evidence of absence."*
- **Impact is for the reviewer, never for test selection.** Graph proximity is anti-correlated with
  breakage (`MASTER.md` §20.3.6).
- The graphical view draws from the persisted edges, so the impact overlay has something to draw.
  Graphify already renders a real page — do not replace it with a mock.

**Done when:** a candidate diff's changed symbol produces an impact report with provenance, and the
graphical view shows the affected subgraph.

---

### Slice 9 — Draft PR and the review queue

**Do**
- Implement the review-queue write path. `review_decisions` is **declared in the schema and never
  written by any application code** — the gate the PR depends on must exist. Record
  `APPROVED` / `REJECTED` / `CHANGES_REQUESTED` / abstention.
- Open a **draft** PR. Never merge. Never approve. BugLens never merges and never deploys —
  permanently (`MASTER.md` §20.3.9).
- The PR body carries the evidence: the bug report, the located code, the baseline and candidate
  test results with commands and exit codes, the per-test outcome diff, the impact report, the
  unresolved risks, and the limitations.

**Blocked on PM O-2.** `sample_repo` has **no git remote**. `gh` is authenticated as
`sairaj2832-star` with `repo` scope, and the BugLens remote is `kushalk-hub/BugLens`. A **private
fixture repository** (e.g. `sairaj2832-star/buglens-target-fixture`) is proposed — but creating an
external repository needs the owner's approval. Implement the PR-building and the gate; do not
create the remote until approved.

**Done when:** a review decision is stored against the suggestion, and a draft PR is opened with
the evidence attached — **not merged**.

---

### Slice 10 — The dataset-agnostic evaluation harness

**Do**
- Implement the harness contract: `DatasetAdapter → NormalisedRecord → Metrics`. All
  dataset-specific mapping lives in the adapter; **no metric, threshold or report code may branch
  on a dataset's identity**. A second dataset must be evaluable by adding an adapter.
- **Fix the metric definitions.** `scripts/evaluate_retrieval.py:68` computes
  `mean Prec@k = len(results)/k` — that is **not precision**. Precision is a true
  intersection-over-retrieved ratio.
- Add F1, a per-configuration comparison (vector-only / hybrid / hybrid+rerank), a **false-positive
  rate on unrelated queries**, and latency.
- Report any metric that cannot be computed as `NOT_APPLICABLE` **with a reason** — never as zero,
  never silently omitted.
- Build the four frozen artefacts: the dataset snapshot, the normalised corpus, the policy snapshot,
  and the expected-results baseline.
- Implement a **provisional adapter** over the current synthetic seed corpus and record its
  baseline — labelled as synthetic and provisional, **not** as a capability claim.
- Add the demo regression check: one frozen submission → one expected report.

**Do not** select the final corpus. A real Kaggle dataset is being obtained; the selection follows
its inspection (Wayfinder tickets 11 → 12). **Do not** rewrite the harness when the dataset
arrives — write an adapter.

**Done when:** `python scripts/evaluate_retrieval.py` runs through the adapter interface, prints
precision / recall / F1 with real negatives, reports `NOT_APPLICABLE` with reasons, and the numbers
are reproducible across two runs.

---

### Slice 11 — Reproducible cold start and CI

**Do**
- One documented command sequence from a fresh clone to a running system with seeded data. Put it
  in `RUN.md` and `README.md`.
- A `.env.example` that actually works. The current one sets a SQLite `DATABASE_URL` that disables
  retrieval.
- Unblock `npm ci`. `package-lock.json` contains `node_modules/reactflow` but `package.json` does
  not declare it, and `npm ci` refuses an out-of-sync lock — both Dockerfiles carry this risk.
- Add CI: `.github/workflows/ci.yml` running the backend suite (with a PostgreSQL service), `ruff`,
  `npm run build` and `npx vitest run`.
- Add the demo regression check to CI.

**Done when:** a fresh clone on a clean machine reaches a working report following only the
documented commands, and CI is green.

---

## 4. Constraints that apply to every slice

- **Follow the module boundaries in `AGENTS.md`.** `backend/` · `ai/` · `retrieval/` ·
  `code_intelligence/` · `shared/` · `database/` · `frontend/`. Cross-module calls go through
  `shared/api_contracts/` models. Never import another module's internals.
- **`shared/` changes are contract changes.** Any change to `shared/api_contracts/` or
  `shared/enums/` requires `docs/api/API_CONTRACTS.md` updated **in the same pull request**. Any
  schema change requires a migration **and** `docs/database/DATABASE_DESIGN.md`.
- **Never fabricate.** Not a test pass, not a match, not a code location, not a patch, not a PR, not
  a root cause. A stage that did not run is `SKIPPED` with a reason and appears in the report's
  `limitations`.
- **The model never decides a verdict and never authors an identifier.** `facts` / `hypotheses` /
  `unknowns` are free-form strings today, so a model can state a non-existent `file:line` and it
  is persisted as a fact. If you touch the LLM path, add the citation check.
- **The frontend stays a thin client.** No retrieval, investigation or verdict logic in React. Use
  `VITE_API_BASE_URL`; never hardcode a local API URL.
- **Preserve the honesty machinery.** The stage summaries, the `source=llm` vs
  `deterministic template` labels, the `embedding_backend` / `reranker` / `origin` labels, the
  per-retriever limitations, the explicit unknowns — these are the product. Do not simplify them
  away.
- **Do not weaken a safety boundary to meet a deadline.** If the sandbox is unavailable, degrade
  and **disclose** — never pretend.

## 5. Verification commands

Run these before claiming anything is done. Report the **actual output**, not a summary.

```bash
# Backend
python -m pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q
python -m ruff check .

# Frontend
cd frontend && npm run build
cd frontend && npx vitest run

# Runtime
python -m uvicorn backend.app.main:app --reload
curl -s localhost:8000/api/v1/health
```

**The current baseline you must not regress:** 212 tests, 0 failures, 5 skipped, ~18 s. The frontend
builds in ~30 s and 69 tests pass in ~25 s. `ruff` is at **102 errors** and should reach **0**.

**Baseline for the demonstration (already verified, 2026-10-21):** at revision `82d6feb`,
`pytest tests/test_blueprints.py` → **2 FAILED** — `Expected /shop/items, got None` and
`Route /api/users not found in []`. Your fixed revision must make the same command pass.

## 6. Required final response

Report:

- **Files changed**, grouped by module.
- **What was actually implemented**, and what was **not** — with the reason (blocked, cut, or
  deferred).
- **Commands run and their real output** — the test counts, the exit codes, the demonstration
  results.
- **The demonstration walkthrough**: the exact commands, in order, that a reviewer runs to see the
  baseline failing, the fixed revision passing, and the three tamper cases refusing `VERIFIED`.
- **The isolation and sandbox posture actually used**, stated plainly.
- **Every remaining blocker**, and which decision (PM O-1 … O-6) or which slice owns it.
- **The `VERIFIED` wording actually shipped**, and whether it is provisional pending PM O-4.

> **Do not report a feature as complete unless you verified it in the current working tree or by
> running the relevant path.** A claim without a command and its output is not a result.
