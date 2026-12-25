# Wayfinder — Backend & AI Workflow (Member 2)

**Owner:** Member 2 — Backend & AI Workflow
**Folders:** `backend/`, `ai/`
**Branch:** `feature/backend-ai`
**Deadline:** All P0 backend/AI work merged **before 23 Oct 2026** (hackathon 24 Oct 2026).
**Source of truth:** `docs/MASTER.md` (features 1, 2, 4, 5, 6, 7, 9) + `docs/api/API_CONTRACTS.md` + `shared/api_contracts/` + `docs/PHASE2_PM_DECISIONS.md` (P0/P1/P2) + `docs/decisions/0006-demo-runtime.md`.

> **Canonical authority:** `docs/MASTER.md` wins on any contradiction. `docs/PHASE2_PM_DECISIONS.md` §24 P0 is the delivery spine. This file is the execution contract for Member 2.

---

## 1. Mission (single sentence)

Own the HTTP API, validation, coordination, error handling, and the investigation workflow (heuristic by default, OpenRouter optional) — **orchestrating** retrieval, code-intelligence, and patch-agent calls without ever deciding pass/fail, never merging, and never mutating Jira fields.

## 2. Scope boundary (what you own vs. what you delegate)

### 2.1 You OWN (implement + ship)

- HTTP layer: routes, request/response validation, error envelope `{ "error": { "code", "message", "details" } }`, CORS, health (`/health`, `/api/v1/health`).
- Orchestration: background investigation lifecycle (PENDING → RUNNING → DONE/FAILED) with timestamps; step persistence; polling endpoint.
- Workflow graph: `InvestigationState`, nodes (retrieve, localize, plan, test, verify), compiled graph, heuristic + LLM planner wiring.
- Report assembly: collect outputs from retrieval + code-intelligence + test runner into the Confluence-style report; include `code_locations`, `history_matches`, test runs, hypotheses, limitations.
- Release-risk scorecard (advisory only): compute from defect trends/severity/reopens/module history; never block a release automatically.
- Runtime telemetry integration surface: accept Prometheus metrics + app logs from M3/M4 inputs and thread into report/hypotheses.
- Duplicate-detection recommendation surface: consume retrieval duplicate results, recommend linking existing issue, never auto-close.
- Human-approval gating at the four boundaries (Jira comment, test file creation, patch/PR, merge-out-of-scope): store decisions in `review_decisions`.
- Honest reporting: "store unavailable" ≠ "no historical match"; limitations always present; model provenance labelled.

### 2.2 You DELEGATE (do NOT implement; call public functions only)

| Capability | Owner | Public function you call |
|---|---|---|
| Hybrid retrieval / duplicate search | M3 | `retrieval.service.search_history()` |
| Seeds / DB schema / migrations | M3 | via DB connection + `database/schema.sql` |
| Localization (top-1 file/symbol) | M4 | `code_intelligence.symbols.localize.localize()` |
| Test execution (subprocess allow-list) | M4 | `code_intelligence.test_runner.runner.run_tests()` |
| Evidence extraction | M4 | `code_intelligence.evidence.extract.extract_evidence()` |
| Graphify adapter (HTML/JSON/MD) | M4 | `code_intelligence.graph.graphify_adapter` |
| Persisted code graph + change-impact | M4 | `code_nodes`/`code_edges` via M4's module |
| PatchAgent / sandbox execution | M4 (critical) | `PatchAgent` protocol implementation (M4 owns) |
| Draft PR creation | M4 (critical, with you) | M4 produces diff + evidence; you gate approval |

**Rule:** Backend calls **public functions only**. Never import another module's internals. All payloads use `shared/api_contracts/` models.

## 3. Features you own (MASTER.md)

| # | Feature | Your deliverable |
|---|---|---|
| 1 | AI-Powered Duplicate Bug Detection | Endpoint + workflow node consuming retrieval duplicate search; recommend linking existing issue; never auto-close. |
| 2 | Intelligent Bug Investigation | Orchestrate the investigation workflow (LangGraph where available, heuristic pipeline otherwise): consume the retrieval DB built by M3 (Jira issues, Confluence docs, RCA reports, comments, resolutions) plus M4 codebase intelligence and optional Prometheus/logs → produce evidence-based root-cause hypotheses. Note: LangGraph orchestration is **not** currently wired into the backend bug-analysis path (MASTER.md §8.2 / §20.3.5); verify before relying on it and fall back to the straight-line pipeline. |
| 4 | Automated Code Changes and Fix Verification | Orchestrate: propose changes → M4 applies in sandbox → M4 runs tests → M4 captures failures → evaluate; create draft PR (approval-gated) with summary + test evidence. |
| 5 | Runtime Logs and Metrics Investigation | Query Prometheus metrics + app logs when bug relates to runtime; correlate with reported defect. |
| 6 | Interactive Agent Execution Monitoring | Persist step status transitions (PENDING→RUNNING→DONE/FAILED) with timestamps; polling endpoint returns live steps + tool calls + elapsed time. |
| 7 | Persistent Investigation Reports | Generate Confluence-style report with all sections; store for future reference; limitations always visible. |
| 9 | Proactive Release Risk Intelligence | Compute risk scores from defect trends/severity/reopens/module history; advisory only. |

## 3.1 Feature detail (objective, dependencies, deliverable)

Each feature below states the **objective**, the **inputs required from which member**, and the **deliverable** M2 must produce. M2 orchestrates; it does not own the underlying capability.

### Feature 1 — AI-Powered Duplicate Bug Detection
- **Objective:** Before a new Jira issue is created, recommend linking an existing issue when a likely duplicate is detected, using semantic similarity, keyword matching, and fuzzy search; display similarity scores and prior resolutions/investigation history.
- **Required from:** M3 — populated retrieval DB + `retrieval.service.search_history()` returning matches with similarity scores, previous resolutions, and `affected_files`. M4 — `affected_files` must name files that exist in the analysed repository.
- **M2 deliverable:** Workflow node consuming duplicate search; endpoint exposing matches; recommendation surface (link existing issue). Never auto-close or mutate Jira fields. Write-back is a comment only, approval-gated.

### Feature 2 — Intelligent Bug Investigation
- **Objective:** Produce evidence-based root-cause hypotheses by combining retrieved historical evidence with codebase intelligence and optional runtime telemetry.
- **Required from:** M3 — retrieval DB (Jira issues, Confluence docs, RCA reports, developer comments, historical resolutions) accessed via `search_history()` (M2 does not connect to Jira/Confluence directly). M4 — localization (`localize()`), code evidence (`extract_evidence()`), Graphify findings. Optional: Prometheus metrics + app logs (M3 provides logging source).
- **M2 deliverable:** Orchestration of the investigation workflow (LangGraph where available; straight-line pipeline otherwise — LangGraph is not currently wired into backend bug analysis, verify before relying on it). Nodes: retrieve → localize → plan → test → verify. Produce hypotheses with cited evidence IDs.
- **Note:** Retrieval of Jira/Confluence/RCA/comments/resolutions is M3's responsibility; M2 consumes the retrieval DB, it does not fetch those sources directly.

### Feature 4 — Automated Code Changes and Fix Verification
- **Objective:** Propose changes to relevant files, apply them in an isolated sandbox, execute tests, capture failures, evaluate results, and create a draft PR with the proposed fix, investigation summary, and test evidence.
- **Required from:** M4 — PatchAgent (OpenHands SDK or smolagents fallback), sandbox execution, candidate diff, test runs. M2 — approval gating.
- **M2 deliverable:** Orchestration: propose → M4 applies in sandbox → M4 runs tests → M4 captures failures → evaluate; create draft PR (approval-gated) carrying summary + test evidence. Patch agent never runs tests (M4 owns execution).

### Feature 5 — Runtime Logs and Metrics Investigation
- **Objective:** When a bug relates to runtime behavior, query Prometheus metrics and application logs; correlate request rates, latency, CPU, error rates with the reported defect.
- **Required from:** M3 — application logging source integration; Prometheus endpoint configuration. M4 — optional code-level correlation.
- **M2 deliverable:** Workflow node that queries metrics/logs when relevant; threads findings into hypotheses and report; labels clearly when telemetry was not available (honest reporting).

### Feature 6 — Interactive Agent Execution Monitoring
- **Objective:** Provide a live view of the investigation: workflow nodes, tool calls, retrieval operations, Graphify queries, execution status, elapsed time, test results.
- **Required from:** M4 — Graphify queries + test results; M3 — retrieval operation status.
- **M2 deliverable:** Persist step status transitions (PENDING→RUNNING→DONE/FAILED) with timestamps; polling endpoint returns live steps, tool calls, elapsed time. Consumed by M1 frontend.

### Feature 7 — Persistent Investigation Reports
- **Objective:** Generate structured, Confluence-style reports (original bug, duplicate results, related issues, RCA/Confluence evidence, Graphify findings, runtime telemetry, hypotheses, proposed changes, sandbox test results, PR links) and store for future reference.
- **Required from:** M3 — matches with `affected_files`; M4 — code locations, Graphify findings, test runs, evidence.
- **M2 deliverable:** Report assembly from all module outputs; persistence; limitations always visible; model provenance labelled.

### Feature 9 — Proactive Release Risk Intelligence
- **Objective:** Analyze historical defect trends, severity distributions, reopened issues, recurring failures, module-specific defect history; generate risk scores and recommendations for release go/no-go.
- **Required from:** M3 — historical defect data; M4 — module/coverage history (optional).
- **M2 deliverable:** Risk scorecard (advisory only, never blocks a release automatically); exposed via endpoint; consumed by M1.

## 4. Critical decisions owned by Member 4 (Member 2 consumes, does not override)

The following decisions are the responsibility of Member 4. Member 2 consumes their outputs and enforces approval boundaries, but does not redefine them. Where a decision is unclear, refer to Member 4's wayfinder and `docs/PHASE2_PM_DECISIONS.md` rather than inventing a new one.

- **Test execution authority.** The repository's own runner is the sole producer of pass/fail. Member 2 records Member 4's `TestRun` results; it never judges them.
- **Verification verdict.** The deterministic verdict (`VERIFIED` / `NOT_VERIFIED` / `NEEDS_REVIEW` / `BLOCKED`) and the test-integrity guard (a deleted, skipped, or modified target test yields `NEEDS_REVIEW`, never `VERIFIED`) are implemented by Member 4 with a versioned policy snapshot. Member 2 persists and surfaces the result.
- **Sandbox isolation.** The isolation posture (hardened Docker for demo, gVisor for production, disposable host, no credentials in the sandbox, one container per task) is owned by Member 4. Member 2 invokes it only.
- **Code graph and change-impact.** The persisted graph (`code_nodes` / `code_edges`, `graph_version` = repository SHA) and change-impact analysis (direct and transitive, with provenance) are owned by Member 4. Member 2 reads them through Member 4's module.
- **Patch agent.** The PatchAgent implementation (OpenHands SDK, or smolagents as fallback) and the rule that the patch agent never runs tests are owned by Member 4.
- **Draft PR gate.** Member 4 produces the diff and evidence; Member 2 enforces the approval boundary and stores the decision in `review_decisions`.

## 5. Key files

- `backend/app/main.py` — app factory, health, CORS.
- `backend/app/api/v1/investigations.py` — POST/GET/poll/report endpoints.
- `backend/app/services/investigation_service.py` — orchestration, background tasks, report assembly.
- `backend/app/repositories/investigation_repository.py` — step/hypothesis/test-run persistence.
- `backend/app/core/state.py` — step status transitions + timestamps.
- `ai/workflows/state.py` — `InvestigationState` TypedDict.
- `ai/workflows/nodes.py` — retrieve/localize/plan/test/verify nodes (call M3/M4 public functions).
- `ai/workflows/investigation_graph.py` — compiled graph.
- `ai/llm/client.py` — heuristic default + OpenRouter fallback.
- `shared/api_contracts/models.py`, `shared/enums/status.py`.

## 6. Contracts you depend on / provide

### 6.1 You NEED (sync Day 1 AM)

| From | What | Sync with |
|---|---|---|
| M3 | `search_history()` returns matches with populated `affected_files` (Graphify hints shape) | M2+M3 Day 1 PM |
| M4 | `localize()` output shape; `run_tests()` output (`TestRun`: exit code, stdout/stderr, per-test); `extract_evidence()` (`CodeEvidence`); Graphify adapter URL | M2+M4 Day 1 PM |
| M1 | Contract freeze agreement on `shared/api_contracts` | M1+M2 Day 1 AM |
| M3+M4 | `HistoryMatch.affected_files` format | M2+M3+M4 Day 1 AM |
| M1+M4 | `CodeLocation` shape (file, symbol, line range, reason) | M1+M2+M4 Day 1 AM |
| M1+M4 | `TestRun` shape | M1+M2+M4 Day 1 AM |

### 6.2 You PROVIDE

- Live investigation polling endpoint (blocks M1).
- Report shape including `code_locations`, `history_matches`, test runs, hypotheses, limitations (blocks M1).
- Verification status enum values + deterministic verdict (blocks M1 rendering).
- Human-approval gating endpoints + stored `review_decisions`.

## 7. Commands

```bash
uvicorn backend.app.main:app --reload
pytest backend/tests ai/tests -q
ruff check .
```

## 8. Acceptance criteria (before 23 Oct)

- [ ] `POST /investigations` → 201, status PENDING.
- [ ] `GET /investigations/{id}` → live steps (PENDING→RUNNING→DONE) with timestamps.
- [ ] `GET /investigations/{id}/report` → `code_locations` + `history_matches` + test runs + hypotheses + limitations.
- [ ] Background workflow runs all nodes (retrieve, localize, plan, test, verify).
- [ ] Heuristic planner works; OpenRouter works when key present; graceful fallback on timeout.
- [ ] Verification status persisted exactly as M4's deterministic verdict (no override).
- [ ] Human-approval gating at 4 boundaries; `review_decisions` stored (incl. rejections).
- [ ] Error envelope on all non-2xx.
- [ ] Honest retrieval reporting (unavailable ≠ no match).
- [ ] All backend/ai tests pass; `ruff check .` green.
- [ ] Reproducible clean checkout path documented.

## 9. Anti-patterns (never do)

- ❌ LLM decides pass/fail — only M4's runner decides.
- ❌ Auto-merge, auto-close Jira, field mutation.
- ❌ Importing retrieval/code-intelligence internals — public functions only.
- ❌ Fabricating test output or similarity scores.
- ❌ Storing secrets/tokens in DB.
- ❌ Overriding M4's verdict or test-integrity guard.
- ❌ Running tests or patch agent inside your process (delegate to M4).

## 10. First 5 actions

1. Read `docs/MASTER.md` §20/§24, `docs/PHASE2_PM_DECISIONS.md`, `docs/api/API_CONTRACTS.md`, `shared/api_contracts/models.py`, `shared/enums/status.py`.
2. Run `pytest backend/tests ai/tests -q` + `ruff check .` to establish baseline.
3. Sync node input/output signatures with M3 and M4 (Day 1 AM) before implementing `nodes.py`.
4. Implement step-status transitions + polling endpoint; wire retrieval node to `search_history()`.
5. Wire report assembly to consume M4's `CodeLocation`/`TestRun`/`CodeEvidence` + M3's matches; ensure limitations always present.
