# Wayfinder — Code Intelligence & Testing (Member 4)

**Owner:** Member 4 — Code Intelligence & Testing
**Folders:** `code_intelligence/`, `tests/`
**Branch:** `feature/code-intelligence`
**Deadline:** All P0 code-intelligence work merged **before 23 Oct 2026** (hackathon 24 Oct 2026).
**Source of truth:** `docs/MASTER.md` (features 2, 3, 4, 7) + `docs/PHASE2_PM_DECISIONS.md` (P0 #1–#10) + `docs/superpowers/plans/2026-10-15-member4-code-intelligence-implementation.md` + `docs/decisions/0006-demo-runtime.md`.

> **Canonical authority:** `docs/MASTER.md` wins on any contradiction. This file owns the **critical decisions** of the system (verification, test integrity, sandbox, code graph, change-impact, patch agent, draft PR gate). Backend (M2) orchestrates; it does not override these.

---

## 1. Mission (single sentence)

Own repo analysis, parsing, localization, deterministic test execution, evidence extraction, Graphify adapter, the persisted code graph, change-impact analysis, the PatchAgent/sandbox, and the draft-PR gate — i.e., everything that turns a proposed fix into a **verified machine result** rather than an AI claim.

## 2. Critical decisions you OWN (do not delegate)

These are the system's load-bearing decisions. M2 consumes your outputs; M2 must not re-decide them.

1. **Test execution is the only producer of pass/fail.** The repo's own runner (pytest/mvn/npm) decides. The LLM never decides pass/fail. (`MASTER.md` §20.3.6, D10.)
2. **Verification verdict logic** is deterministic: `VERIFIED` / `NOT_VERIFIED` / `NEEDS_REVIEW` / `BLOCKED`, backed by a **versioned policy snapshot**. M2 persists/surfaces; you implement.
3. **Test-integrity guard (flagship):** a deleted, skipped, or modified target test must yield `NEEDS_REVIEW`, never `VERIFIED`. Requires content hash of each target test file at baseline revision + JUnit XML per-test outcomes. (`PHASE2_PM_DECISIONS.md` §5.3.)
4. **Baseline vs candidate comparison** under the same declared command and policy.
5. **Sandbox isolation posture:** hardened Docker (demo) → gVisor (prod) → remote VM; one container per task; no credentials in sandbox; no `--privileged`; overlay upperdir; host-side wall-clock kill; `sandbox_runs` audit row per execution. (`MASTER.md` §20.3.7.)
6. **Patch agent never runs tests.** It returns a candidate diff only. Tests run deterministically here. (`MASTER.md` §20.3.5.)
7. **Persisted code graph:** `code_nodes` + `code_edges`, `graph_version` = repo SHA (duplicate-node guard `UNIQUE(repo, kind, key)`). Graphify feeds into these tables; it is **not** the system of record. (`MASTER.md` §20.3.4.)
8. **Change-impact analysis:** direct + transitive impact from persisted `code_edges` with provenance (`source`, `confidence`, `graph_version`, `evidence_id`). For the reviewer, never for test selection.
9. **Draft PR gate:** PR carries evidence; never merged by BugLens. Stored `review_decisions` (incl. rejections) feed threshold retuning.
10. **Test selection basis:** coverage + execution history, **not** graph proximity (proximity is anti-correlated with breakage). (`MASTER.md` §20.3.6.)

## 3. Scope boundary (what you own vs. what you delegate)

### 3.1 You OWN (implement + ship) — all critical

- Repo parsing: tree-sitter + `tree-sitter-language-pack` (305–372 grammars, sub-ms/file); structural chunks with sliding-window fallback on `ERROR` nodes.
- Symbols: `tags.scm`-style def+ref queries (aider Apache-2.0 queries).
- Localization: BL-001 → `blueprints.py`/`register_blueprint` top-1 (already done; confirm).
- Test discovery + execution: allow-list validator + subprocess runner capturing `TestRun` (exit code, stdout/stderr, per-test via JUnit XML).
- Evidence extraction: `extract_evidence()` → `CodeEvidence`.
- Graphify adapter: returns HTML/JSON/MD; iframe URL for frontend.
- Persisted code graph + change-impact analysis (P0).
- PatchAgent + sandbox execution + candidate diff (P0).
- Draft PR creation carrying evidence (P0, approval-gated).
- Missing-regression-test detection (P1): did fix commit touch a test file? does that test cover changed lines? `none`/`partial`/`covered`.
- Coverage instrumentation + `coverage_map` (P2).
- Test generation (coverage-guided, LLM) (P2).

### 3.2 You DELEGATE (do NOT implement; provide public functions)

| Capability | Owner | Your public function consumed by |
|---|---|---|
| HTTP API / orchestration / report assembly | M2 | M2 calls your public functions |
| Retrieval / duplicate search / seeds / DB | M3 | you read DB via M3's schema; you do NOT own schema (coordinate) |
| Frontend rendering | M1 | M1 renders your `CodeLocation`/`TestRun`/Graphify URL |

**Rule:** you expose **public functions** only; M2 never imports your internals. All payloads use `shared/api_contracts/`.

## 4. Features you own (MASTER.md)

| # | Feature | Your deliverable |
|---|---|---|
| 2 | Intelligent Bug Investigation | Codebase intelligence (Graphify) for affected code paths; prioritized files; optional runtime correlation input. |
| 3 | Graphify-Powered Codebase Intelligence | Build knowledge graph of files/functions/modules/dependencies; query component connections, affected paths, prioritized files. Feeds retrieval (complements pgvector). |
| 4 | Automated Code Changes and Fix Verification | Apply proposed changes in isolated sandbox, execute tests, capture failures, evaluate; create draft PR with fix + summary + test evidence. |
| 7 | Persistent Investigation Reports | Code locations, Graphify findings, sandbox test results in report. |

## 5. Key files

- `code_intelligence/symbols/localize.py` — localization (BL-001 top-1).
- `code_intelligence/test_runner/allowlist.py` — permitted pytest commands only.
- `code_intelligence/test_runner/runner.py` — subprocess runner → `TestRun` (+ JUnit XML per-test).
- `code_intelligence/evidence/extract.py` — `extract_evidence()` → `CodeEvidence`.
- `code_intelligence/graph/graphify_adapter.py` — HTML/JSON/MD + iframe URL.
- `code_intelligence/patch_agent/` (new) — `PatchAgent` protocol + OpenHands SDK / smolagents fallback.
- `code_intelligence/change_impact/` (new) — direct+transitive impact from `code_edges`.
- `code_intelligence/graph/persisted_graph.py` (new) — `code_nodes`/`code_edges` with `graph_version`=SHA.
- `code_intelligence/tests/`, `tests/`.

## 6. Database coordination (with M3)

You consume and extend the DB schema. Any new table/column requires:
- `database/schema.sql` update + migration + `docs/database/DATABASE_DESIGN.md` update + team notice (M3 leads schema).
- `code_nodes`: `UNIQUE(repo, kind, key)` duplicate guard.
- `code_edges`: `graph_version` = repo SHA; provenance columns `source`, `confidence`, `evidence_id`.
- `coverage_map`: keyed by `run_id`.
- `sandbox_runs`: audit trail per execution (repo, SHA, image, command, exit code, timeout flag, timings).

## 7. Commands

```bash
pytest code_intelligence/tests -q
pytest tests -q
ruff check .
```

## 8. Acceptance criteria (before 23 Oct)

### P0 (must ship)
- [ ] `sample_repo` with two clean revisions (buggy baseline whose target test fails; fixed revision whose same test passes).
- [ ] Pinned revision end-to-end (investigation, evidence rows, run records, report name the SHA).
- [ ] Per-test outcome capture (JUnit XML), not just counts.
- [ ] Test-integrity guard: deleted/skipped/modified target test → `NEEDS_REVIEW`, never `VERIFIED` (tamper demo).
- [ ] Deterministic verdict function with versioned policy snapshot (`VERIFIED`/`NOT_VERIFIED`/`NEEDS_REVIEW`/`BLOCKED` all reachable).
- [ ] Baseline vs candidate comparison under same declared command + policy.
- [ ] `PatchAgent` + delegated agent in sandbox → candidate diff; agent never runs tests.
- [ ] Change-impact analysis (direct + transitive) from persisted `code_edges` with provenance.
- [ ] Persisted code graph (`code_nodes`+`code_edges`, `graph_version`=SHA) — also what the graphical view draws from.
- [ ] Draft PR to target repo carrying evidence, never merged.
- [ ] Review-queue write path against `review_decisions`.
- [ ] Honest retrieval consumption (you provide files that exist in analysed repo).
- [ ] BL-001 → `blueprints.py`/`register_blueprint` top-1.
- [ ] All code_intelligence tests pass; `ruff check .` green.

### P1 (ship if critical path safe)
- [ ] tree-sitter parsing + personalised PageRank (only if beats current ranking on frozen benchmark) + structural chunking with sliding-window fallback.

### P2 (deferred)
- [ ] Coverage instrumentation + `coverage_map` + missing-regression-test detection + coverage-guided generation.

## 9. Anti-patterns (never do)

- ❌ LLM runs tests or decides pass/fail.
- ❌ Graph drives test selection (proximity anti-correlated with breakage).
- ❌ Fabricated test output.
- ❌ Replacing canonical `code_nodes`/`code_edges` with Graphify as system of record (Graphify conditional for change-impact only).
- ❌ Auto-merge or committing/pushing from the agent.
- ❌ LLM-extracted graph edges (0.48–0.70 hallucination); observed edges only.
- ❌ `--privileged`, docker.sock mount, `seccomp=unconfined`, or credentials in sandbox.

## 10. First 5 actions

1. Read `docs/MASTER.md` §20.3.3/§20.3.4/§20.3.6/§20.3.7, `docs/PHASE2_PM_DECISIONS.md` §24, `docs/superpowers/plans/2026-10-15-member4-code-intelligence-implementation.md`.
2. Run `pytest code_intelligence/tests -q` + `ruff check .` baseline.
3. Confirm BL-001 localization top-1.
4. Sync `CodeLocation`/`TestRun`/`affected_files` shapes with M1+M2+M3 (Day 1 AM) before implementing viewers/runner.
5. Implement deterministic verdict + test-integrity guard (tamper demo) as the first P0 deliverable.
