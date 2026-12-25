Thus, on the starting page, we will have a workflow or flowchart which will explain our project flow:
1. Creation of the work
2. Uploading it to the system
3. Other workflows (continuous workflow)# BugLens Demo — Complete Remaining Work Plan

**Status:** All tests pass (56), `/health` endpoint works, Graphify-Labs adapter added (Option B).
**Date:** 2026-10-15
**Target:** 4-day vertical slice demo — bug → historical search → code localisation → test run → evidence report

---

## Executive Summary

| Workstream | Lead | Overall Progress | Critical Path |
|------------|------|------------------|---------------|
| 1. Core Architecture (FastAPI + React) | Member 2 (API) + Member 1 (UI) | **80%** | Frontend generation + polling wiring |
| 2. Data & Retrieval (SQLite + FTS5) | Member 3 | **85%** | Seed loading + retrieval-service wiring |
| 3. Basic Investigation (code + tests) | Member 4 + Member 2 | **90%** | Test runner + evidence extraction |
| 4. Evidence Report | Member 2 (assembly) + Member 1 + Member 4 | **75%** | Frontend report page + interactive elements |

---

## 🎯 Demo Flow (Must Work End-to-End)

```
User submits bug → POST /investigations → 201 Created
    ↓
Background workflow starts (LangGraph) → status RUNNING
    ↓
Step 2: Retrieval → HistoryMatch[] (affected_files hints)
    ↓
Step 3: Code Intelligence → CodeLocation[] (file + symbol + lines)
    ↓
Step 4: AI Planning → hypotheses + ordered steps
    ↓
Step 5: Test Execution → TestRun (real pytest in sandbox)
    ↓
Step 6: Evidence Extraction → CodeEvidence + TestEvidence
    ↓
Step 7: Verification (deterministic) → VerificationStatus
    ↓
Step 8: Report Assembly → ReportResponse
    ↓
Frontend polls GET /investigations/{id} → shows live steps
    ↓
User opens GET /investigations/{id}/report → sees full evidence
    ↓
Human review → ReviewDecision (read-only in demo)
```

---

## 📋 Remaining Work by Workstream

### Workstream 1: Core Architecture (Member 2 + Member 1)

| # | Task | Owner | Files | Effort | Blockers |
|---|------|-------|-------|--------|----------|
| 1.1 | **Background workflow execution** | M2 | `backend/app/services/investigation_service.py`, `backend/app/core/state.py` | 1 day | Requires LangGraph compilation (WS 3.1) |
| 1.2 | **Step status transitions (PENDING→RUNNING→DONE/FAILED)** | M2 | `backend/app/core/state.py`, `investigation_repository.py` | 0.5 day | 1.1 |
| 1.3 | **Frontend generation from spec** | M1 | Run Antigravity on `frontend/FRONTEND_BUILD_SPEC.md` | 0.5 day | None |
| 1.4 | **Frontend polling hook wiring** | M1 | `src/hooks/usePolling.ts`, `useInvestigation.ts` | 0.5 day | 1.3 |
| 1.5 | **Frontend report page with code locations** | M1 | `src/pages/ReportPage.tsx`, `EvidenceCard.tsx` | 1 day | 1.3 + WS 3.3 |
| 1.6 | **Error handling + loading states** | M1 | `ErrorBanner.tsx`, `Spinner.tsx`, `ApiError` | 0.5 day | 1.3 |
| 1.7 | **CORS + VITE_API_BASE_URL config** | M1 | `.env.example`, `vite.config.ts` | 0.25 day | None |

**WS1 Critical Path:** 1.1 → 1.2 → 1.4 → 1.5 (Frontend blocked on backend async workflow)

---

### Workstream 2: Data & Retrieval (Member 3)

| # | Task | Owner | Files | Effort | Blockers |
|---|------|-------|-------|--------|----------|
| 2.1 | **Load seeds into SQLite (demo) / Postgres (prod)** | M3 | `scripts/load_seeds.py`, `database/seeds/` | 0.5 day | None |
| 2.2 | **Wire retrieval service into workflow** | M3 | `retrieval/service.py` → `ai/workflows/nodes.py` | 0.5 day | LangGraph node (WS 3.1) |
| 2.3 | **Enrichment: comments + previous_fix into body** | M3 | `retrieval/indexing/enrichment.py` (done) → loaders | 0.25 day | 2.1 |
| 2.4 | **Hybrid search: FTS5 + TF-IDF + RRF (demo)** | M3 | `retrieval/hybrid_search/` (done) | 0.25 day | 2.1 |
| 2.5 | **Webhook handlers (Jira/GitHub) + verification** | M3 | `retrieval/webhooks/` (done) | 0.25 day | None |
| 2.6 | **DB-backed tests in CI (Postgres)** | M3 | `retrieval/tests/test_search.py` (skipped locally) | 0.5 day | CI setup |

**WS2 Critical Path:** 2.1 → 2.2 (Retrieval must feed workflow)

---

### Workstream 3: Basic Investigation (Member 4 + Member 2)

| # | Task | Owner | Files | Effort | Blockers |
|---|------|-------|-------|--------|----------|
| 3.1 | **LangGraph workflow compilation** | M2 | `ai/workflows/state.py`, `nodes.py`, `investigation_graph.py` (compile `StateGraph`) | 1 day | None |
| 3.2 | **Workflow nodes: retrieve → localize → plan → test → verify** | M2 | `ai/workflows/nodes.py` | 1 day | 3.1 |
| 3.3 | **Test runner (allow-list + subprocess + sandbox)** | M4 | `code_intelligence/test_runner/runner.py`, `allowlist.py` | 1 day | None |
| 3.4 | **Evidence extraction (code + test → CodeEvidence)** | M4 | `code_intelligence/evidence/extract.py` | 0.5 day | 3.3 |
| 3.5 | **Repository discovery + commit verification** | M4 | `code_intelligence/repository/repo.py` | 0.5 day | None |
| 3.6 | **Graphify-Labs adapter + agent integration** | M4 | `code_intelligence/graph/graphify_adapter.py` (done) → agent | 0.5 day | 3.1 |
| 3.7 | **Sandbox Docker image (for test execution)** | M4 | `docker/sandbox.Dockerfile` (new) | 0.5 day | 3.3 |

**WS3 Critical Path:** 3.1 → 3.2 → 3.3/3.4 (Agent needs compiled graph + test runner)

---

### Workstream 4: Evidence Report (Member 2 + Member 1 + Member 4)

| # | Task | Owner | Files | Effort | Blockers |
|---|------|-------|-------|--------|----------|
| 4.1 | **Frontend ReportPage with interactive code locations** | M1 | `src/pages/ReportPage.tsx`, `EvidenceCard.tsx` | 1 day | 1.3 + WS 3.3 |
| 4.2 | **Graphify HTML iframe embed in report** | M1 | `ReportPage.tsx` → iframe `graph.html` | 0.5 day | Option B adapter |
| 4.3 | **Step detail expansion (evidence + LLM reasoning)** | M1 | `StepList.tsx` + expand panel | 0.5 day | 1.5 |
| 4.4 | **Side-by-side diff: synthetic match vs current bug** | M1 | New component `MatchDiff.tsx` | 0.5 day | 4.1 |
| 4.5 | **Test output viewer (collapsible stdout/stderr)** | M1 | `TestRunViewer.tsx` | 0.5 day | WS 3.3 |
| 4.6 | **Skeleton screens + progress bar** | M1 | `Skeleton.tsx`, progress component | 0.5 day | 1.3 |
| 4.7 | **Verification status badge + limitations always visible** | M1 | `VerificationBadge.tsx` | 0.25 day | 1.5 |

**WS4 Critical Path:** 1.5 (report page) ← 1.3 (generation) + 3.3 (code locations data)

---

## 🔗 Cross-Workstream Dependencies

```
WS3.1 (LangGraph compile)
    ├─→ WS3.2 (workflow nodes)
    │      ├─→ WS2.2 (retrieval node)
    │      ├─→ WS3.3 (test runner node)
    │      ├─→ WS3.4 (evidence node)
    │      └─→ WS3.6 (graphify adapter node)
    ├─→ WS1.1 (background execution)
    │      └─→ WS1.2 (step transitions)
    │           └─→ WS1.4 (frontend polling)
    │                └─→ WS1.5 (report page)
    │                     └─→ WS4.1-4.7 (report polish)
    └─→ WS4.2 (graphify iframe in report)
```

**Longest path:** WS3.1 → WS3.2 → WS3.3 → WS1.1 → WS1.2 → WS1.4 → WS1.5 → WS4.1 ≈ **5 days sequential**

**Parallelization opportunities:**
- WS2.1, WS2.4, WS3.5, WS3.7 can run in parallel with WS3.1
- WS1.3 (frontend gen) can start immediately
- WS4 polish can start once 1.5 works

---

## 📦 What's Already Done (Do Not Re-Do)

| Area | Completed |
|------|-----------|
| `/health` endpoint (root + `/api/v1`) | ✅ |
| Shared contracts (`shared/api_contracts`, `shared/enums`) | ✅ |
| Validation error envelope (400 not 422) | ✅ |
| LLM client + providers + fallback | ✅ |
| Heuristic planner (deterministic) | ✅ |
| Repo graph builder (AST-based) | ✅ |
| Deterministic localize (BL-001 top-1) | ✅ |
| 3 Graphify agent tools | ✅ |
| LangGraph-optional agent wrapper | ✅ |
| Evidence seam (`localization.py`) + `code_evidence` persistence | ✅ |
| Graphify-Labs adapter (Option B) | ✅ |
| In-memory repository mode | ✅ |
| SQLite demo schema + FTS5 | ✅ |
| Retrieval enrichment + hybrid search | ✅ |
| Dockerfiles (backend + frontend) | ✅ |
| Frontend build spec (for Antigravity) | ✅ |

---

## ⏱️ Suggested 5-Day Sprint Plan

| Day | Focus | Deliverable |
|-----|-------|-------------|
| **Day 1** | WS3.1 + WS2.1 + WS1.3 | Compiled LangGraph workflow; seeds loaded; frontend generated |
| **Day 2** | WS3.2 + WS3.3 + WS1.1 | Workflow nodes + test runner + background execution |
| **Day 3** | WS3.4 + WS2.2 + WS1.2 | Evidence extraction + retrieval wired + step transitions |
| **Day 4** | WS1.4 + WS1.5 + WS4.1 | Frontend polling + report page + code locations |
| **Day 5** | WS4.2-4.7 + WS3.6 + polish | Graphify iframe, diff viewer, test output, demo rehearsal |

---

## ⚠️ Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| LangGraph compilation takes longer | Medium | Blocks WS1.1, WS3.2 | Start Day 1 AM; pair M2 + M4 |
| Test sandbox Docker build fails | Medium | Blocks WS3.3 | Use subprocess fallback first; Docker as stretch |
| Frontend generation misses types | Low | Blocks WS1.5 | Validate against `shared/` contracts before gen |
| Postgres not available for demo | High (local) | Retrieval degrades to `[]` | SQLite FTS5 already works; demo uses synthetic seeds |
| Graphify-Labs not installable | Low | Option B fails | Custom tools already work (Option A fallback) |

---

## ✅ Definition of Done (Demo)

- [ ] `POST /investigations` → 201 → `GET /investigations/{id}/report` shows `code_locations` + `history_matches`
- [ ] Frontend polls `/investigations/{id}` → live step list (PENDING→RUNNING→DONE)
- [ ] Report page renders: history matches (with SYNTHETIC tags), code locations (file+symbol+lines), hypotheses, facts, unknowns, test runs, limitations
- [ ] Graphify `graph.html` iframe embedded in report (Option B)
- [ ] BL-001 bug → `blueprints.py`/`register_blueprint` top-1 in code locations
- [ ] `GET /health` → 200 with `{"database":"down","llm":"unconfigured"}` (demo mode)
- [ ] All 56 tests pass; `ruff check` clean

---

## Next Immediate Actions

1. **Start LangGraph workflow compilation** (WS3.1) — unblocks everything
2. **Run seeds** (WS2.1) — parallel, no blocker
3. **Generate frontend** (WS1.3) — parallel, no blocker
4. **Build test runner** (WS3.3) — parallel, no blocker

Want me to start on **WS3.1 (LangGraph compilation)** now? It's the single biggest unlock.