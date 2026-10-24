# BugLens Demo — Detailed Task Assignment for 4 Members

**Date:** 2026-10-15  
**Target:** Demo-ready in 2 days  
**Source of truth:** `FRONTEND_BUILD_SPEC.md`, `DEMO_REMAINING_WORK_PLAN.md`, `FRONTEND_ANALYSIS.md`

---

## 🎯 Golden Rules (No Hallucination)

1. **Only implement files listed below** — nothing extra
2. **Follow `FRONTEND_BUILD_SPEC.md` exactly** — types, contracts, API paths
3. **No business logic in frontend** — thin client only
4. **Use `VITE_API_BASE_URL`** — never hardcode API URL
5. **Handle shared error envelope** — `{ "error": { "code", "message", "details" } }`
6. **All async views need:** loading, empty, error states
7. **Mirror `shared/api_contracts`** — no invented fields

---

## 👤 Member 1 — Frontend Developer (Lead)

**Owns:** `frontend/` entirely  
**Branch:** `feature/frontend`  
**Collaborators:** Member 2 (API contract), Member 4 (report layout)

### Day 1 — Foundation (Morning)
```bash
# 1. Generate base app from spec (Antigravity)
# Input: frontend/FRONTEND_BUILD_SPEC.md
# Output: Complete src/ structure
```

**Verify generated files exist:**
```
frontend/src/
├─ main.tsx
├─ App.tsx
├─ index.css
├─ vite-env.d.ts
├─ types/
│  ├─ index.ts
│  ├─ enums.ts
│  ├─ investigation.ts
│  └─ report.ts
├─ services/
│  ├─ apiClient.ts
│  └─ investigations.ts
├─ hooks/
│  ├─ usePolling.ts
│  └─ useInvestigation.ts
├─ components/
│  ├─ Layout.tsx
│  ├─ StatusBadge.tsx
│  ├─ StepList.tsx
│  ├─ EvidenceCard.tsx
│  ├─ SyntheticTag.tsx
│  ├─ ErrorBanner.tsx
│  └─ Spinner.tsx
├─ pages/
│  ├─ SubmitBugPage.tsx
│  ├─ InvestigationPage.tsx
│  └─ ReportPage.tsx
└─ tests/
   ├─ apiClient.test.ts
   ├─ SubmitBugPage.test.tsx
   ├─ StepList.test.tsx
   └─ ReportPage.test.tsx
```

### Day 1 — Foundation (Afternoon)
| Task | File | Spec Reference |
|------|------|----------------|
| Fix TypeScript errors | All `src/` | — |
| Wire `VITE_API_BASE_URL` | `.env.example`, `vite.config.ts` | Sec 2, 8 |
| Verify CORS works | `vite.config.ts` proxy or direct | Sec 3.4 |
| Run `npm run build` — must pass with **zero TS errors** | — | Sec 14.2 |

### Day 2 — Core Pages (Morning)
| Task | File | Spec Section | Key Requirements |
|------|------|--------------|------------------|
| SubmitBugPage | `src/pages/SubmitBugPage.tsx` | 10.1 | All fields, client validation, error banner, "Load sample" button |
| InvestigationPage | `src/pages/InvestigationPage.tsx` | 10.2 | `useInvestigation` hook, StepList, status badge, "View report" link |
| ReportPage | `src/pages/ReportPage.tsx` | 10.3 | All 7 sections, limitations always visible, 409 → retry |

### Day 2 — Polish Components (Afternoon)
| Component | File | Purpose |
|-----------|------|---------|
| `CodeLocationCard.tsx` | `src/components/CodeLocationCard.tsx` | File + symbol + line range + reason |
| `HypothesisCard.tsx` | `src/components/HypothesisCard.tsx` | Statement + status + confidence |
| `TestRunViewer.tsx` | `src/components/TestRunViewer.tsx` | Collapsible stdout/stderr |
| `GraphView.tsx` | `src/components/GraphView.tsx` | **Iframe for Graphify `graph.html`** (Option B) |
| `MatchDiff.tsx` | `src/components/MatchDiff.tsx` | Side-by-side synthetic vs current bug |
| `Skeleton.tsx` | `src/components/Skeleton.tsx` | Skeleton screens |
| `ProgressBar.tsx` | `src/components/ProgressBar.tsx` | Investigation progress |
| `Toast.tsx` | `src/components/Toast.tsx` | Toast notifications |

### Day 2 — Integration (Late Afternoon)
| Task | File | Spec Section |
|------|------|--------------|
| Embed GraphView in ReportPage | `src/pages/ReportPage.tsx` | 10.3 + Option B |
| Add progress bar to InvestigationPage | `src/pages/InvestigationPage.tsx` | 10.2 |
| Add toast notifications for errors | `src/components/Toast.tsx` | 11 |
| Run `npm run build` — zero TS errors | — | 14.2 |
| Run `npm test` — all pass | — | 14.8 |

---

## 👤 Member 2 — Backend & AI Workflow (Lead)

**Owns:** `backend/`, `ai/`  
**Branch:** `feature/backend-ai`  
**Collaborators:** Member 1 (UI), Member 3 (data), Member 4 (code intelligence)

### Day 1 — LangGraph Workflow (Morning) — **CRITICAL PATH**
| Task | File | Purpose |
|------|------|---------|
| Workflow state definition | `ai/workflows/state.py` | `InvestigationState` TypedDict with all step data |
| Node: retrieve | `ai/workflows/nodes.py` | Calls `retrieval.service.search_history()` |
| Node: localize | `ai/workflows/nodes.py` | Calls `code_intelligence.localization.localize()` |
| Node: plan | `ai/workflows/nodes.py` | Calls `ai.llm.client.get_planner()` → heuristic/LLM |
| Node: test | `ai/workflows/nodes.py` | Calls `code_intelligence.test_runner.run_tests()` |
| Node: verify | `ai/workflows/nodes.py` | Deterministic verification |
| Compile StateGraph | `ai/workflows/investigation_graph.py` | Replace plain function with compiled graph |

### Day 1 — Background Execution (Afternoon)
| Task | File | Purpose |
|------|------|---------|
| Background workflow start | `backend/app/services/investigation_service.py` | Async `create_investigation` → spawn workflow |
| Step status transitions | `backend/app/core/state.py` | PENDING → RUNNING → DONE/FAILED with timestamps |
| Step persistence | `backend/app/repositories/investigation_repository.py` | Save/load steps, hypotheses, test runs |
| Polling endpoint | `backend/app/api/v1/investigations.py` | `GET /investigations/{id}` returns live steps |

### Day 2 — Integration (Morning)
| Task | File | Purpose |
|------|------|---------|
| Report includes `code_locations` | `backend/app/services/investigation_service.py` | Pass locations from workflow to report |
| Report includes `history_matches` | `backend/app/services/investigation_service.py` | Pass matches from workflow to report |
| LLM planner wiring | `ai/llm/client.py` → `investigation_graph.py` | `LLM_PROVIDER=openrouter` works |
| Health endpoint | `backend/app/main.py` | `/health` (root) + `/api/v1/health` (done) |

### Day 2 — E2E Verification (Afternoon)
| Task | Command | Expected |
|------|---------|----------|
| Full demo flow | `POST /investigations` → poll → report | All steps show, report has code_locations + history_matches |
| BL-001 test | Submit BL-001 bug | Report shows `blueprints.py` + `register_blueprint` |
| Tests pass | `pytest backend/tests ai/tests -q` | 100% pass |

---

## 👤 Member 3 — Retrieval, Database & Integrations

**Owns:** `retrieval/`, `database/`  
**Branch:** `feature/retrieval-integrations`  
**Collaborators:** Member 2 (workflow), Member 4 (affected_files hints)

### Day 1 — Data & Seeds (Morning)
| Task | File | Purpose |
|------|------|---------|
| Load seeds into SQLite | `scripts/load_seeds.py` | Populate demo DB with synthetic bugs |
| Verify seeds loaded | `database/seeds/seed_documents_full.json` | Check `affected_files` populated |
| Run retrieval tests | `pytest retrieval/tests -q` | All pass (skip Postgres tests) |

### Day 1 — Workflow Integration (Afternoon)
| Task | File | Purpose |
|------|------|---------|
| Wire retrieval → workflow node | `retrieval/service.py` → `ai/workflows/nodes.py` | `retrieve_node` calls `search_history()` |
| Ensure `affected_files` populated | `retrieval/indexing/enrichment.py` | `HistoryMatch.affected_files` for Graphify hints |
| Verify BL-001 returns match | `retrieval/hybrid_search/search.py` | Search for "blueprint prefix" returns synthetic match |

### Day 2 — Verification (All Day)
| Task | File | Purpose |
|------|------|---------|
| Hybrid search demo | `retrieval/hybrid_search/search.py` | FTS5 + TF-IDF + RRF works |
| Webhook handlers | `retrieval/webhooks/handler.py` | Jira/GitHub webhooks (optional for demo) |
| Integration test | `POST /investigations` → check `history_matches` in report | End-to-end retrieval works |

---

## 👤 Member 4 — Code Intelligence & Testing

**Owns:** `code_intelligence/`, `tests/`  
**Branch:** `feature/code-intelligence`  
**Collaborators:** Member 2 (workflow), Member 3 (affected_files), Member 1 (report layout)

### Day 1 — Test Runner (Morning) — **BLOCKS WS3.3**
| Task | File | Purpose |
|------|------|---------|
| Allow-list validator | `code_intelligence/test_runner/allowlist.py` | Validates only permitted pytest commands |
| Test runner (subprocess) | `code_intelligence/test_runner/runner.py` | Runs pytest in sample_repo, captures TestRun |
| Test runner tests | `code_intelligence/tests/test_runner.py` | Unit tests with fake sandbox |

### Day 1 — Graphify Integration (Afternoon)
| Task | File | Purpose |
|------|------|---------|
| Graphify adapter → workflow | `code_intelligence/graph/graphify_adapter.py` → `ai/workflows/nodes.py` | `localize_node` can use Graphify JSON |
| Agent integration | `ai/workflows/localization_agent.py` | Uses Graphify adapter as tool |
| Verify BL-001 top-1 | `code_intelligence/symbols/localize.py` | Already done — confirm |

### Day 2 — Evidence & E2E (All Day)
| Task | File | Purpose |
|------|------|---------|
| Evidence extraction | `code_intelligence/evidence/extract.py` | `extract_evidence()` → `CodeEvidence` |
| Test runner → workflow | `code_intelligence/test_runner/runner.py` → `ai/workflows/nodes.py` | `test_node` calls runner |
| E2E: BL-001 full flow | `pytest backend/tests/test_graphify_e2e.py` | Code locations in report |

---

## 📋 Cross-Member Sync Points (Must Communicate)

| Sync Point | Members | When | What |
|------------|---------|------|------|
| API contract frozen | M1 + M2 | Day 1 AM | `shared/api_contracts` no changes after |
| Workflow node signatures | M2 + M3 + M4 | Day 1 AM | Node input/output types agreed |
| `HistoryMatch.affected_files` format | M2 + M3 + M4 | Day 1 AM | Graphify hints shape |
| `CodeLocation` shape in report | M1 + M2 + M4 | Day 1 AM | Frontend rendering |
| `TestRun` shape in report | M1 + M2 + M4 | Day 1 AM | Frontend TestRunViewer |
| Background workflow ready | M2 → M1 | Day 1 PM | Frontend can poll |
| Graphify adapter ready | M4 → M2 | Day 1 PM | Workflow can use it |

---

## ✅ Definition of Done (Per Member)

### Member 1 (Frontend)
- [ ] `npm run build` — zero TS errors
- [ ] `npm test` — all pass
- [ ] Submit bug → navigates to investigation page
- [ ] Investigation page polls → shows live steps
- [ ] Report page renders all 7 sections + Graphify iframe
- [ ] Loading/error/empty states everywhere

### Member 2 (Backend + AI)
- [ ] `POST /investigations` → 201, status PENDING
- [ ] `GET /investigations/{id}` → live steps (PENDING→RUNNING→DONE)
- [ ] `GET /investigations/{id}/report` → code_locations + history_matches
- [ ] Background workflow runs all 5 nodes
- [ ] LangGraph compiled, heuristic + LLM planners work
- [ ] All backend/ai tests pass

### Member 3 (Retrieval)
- [ ] Seeds loaded in SQLite
- [ ] `retrieval/service.py` returns matches for BL-001
- [ ] `affected_files` populated on matches
- [ ] Retrieval node integrated in workflow
- [ ] All retrieval tests pass (skipped Postgres OK)

### Member 4 (Code Intelligence)
- [ ] Test runner executes pytest, returns TestRun
- [ ] Allow-list rejects non-permitted commands
- [ ] Graphify adapter returns HTML/JSON/MD
- [ ] Evidence extraction returns CodeEvidence
- [ ] BL-001 → `blueprints.py`/`register_blueprint` top-1
- [ ] All code_intelligence tests pass

---

## 🚨 Emergency Cut List (If Time Runs Out)

| Feature | Cut If | Owner |
|---------|--------|-------|
| MatchDiff component | Day 2 PM tight | M1 |
| TestRunViewer component | Day 2 PM tight | M1 |
| GraphView iframe | Day 2 PM tight | M1 |
| Skeleton/ProgressBar/Toast | Day 2 PM tight | M1 |
| LLM planner (keep heuristic only) | Day 2 AM tight | M2 |
| Webhook handlers | Not demo-critical | M3 |
| Evidence extraction | Day 2 PM tight | M4 |
| Test runner sandbox Docker | Use subprocess fallback | M4 |

---

## 📞 Communication Protocol

- **Slack/Teams channel:** `#buglens-demo`
- **Daily standup:** 9:00 AM (15 min)
- **Mid-day sync:** 1:00 PM (15 min) — blockers only
- **EOD demo rehearsal:** 5:00 PM (30 min)
- **Blocker > 30 min:** Post in channel immediately

---

## 📁 Reference Files (Read These First)

| File | Purpose |
|------|---------|
| `frontend/FRONTEND_BUILD_SPEC.md` | Complete frontend spec |
| `docs/api/API_CONTRACTS.md` | Frozen API contracts |
| `shared/api_contracts/models.py` | TypeScript types source |
| `docs/DEMO_REMAINING_WORK_PLAN.md` | Full remaining work |
| `docs/FRONTEND_ANALYSIS.md` | This analysis |
| `docs/architecture/system_architecture.md` | System diagrams |
| `docs/workflows/investigation_workflow.md` | 9-step workflow |

---

**All members:** Read your section + sync points above. Start Day 1 AM with your Morning tasks. Post blockers immediately. No hallucination — only implement listed files.