# BugLens Frontend — Current State Analysis & Demo Implementation Plan

**Date:** 2026-10-15  
**Status:** Config complete, spec complete, **zero implementation** (`src/` folder does not exist)

---

## 📊 Current State Summary

| Aspect | Status |
|--------|--------|
| Config files (package.json, vite, tailwind, tsconfig, eslint) | ✅ Complete |
| Dependencies installed (`node_modules/`) | ✅ Complete |
| Build specification (`FRONTEND_BUILD_SPEC.md`) | ✅ Complete (549 lines) |
| TypeScript types mirroring `shared/api_contracts` | ❌ Not created |
| API client (`apiClient.ts`, `investigations.ts`) | ❌ Not created |
| React hooks (`usePolling`, `useInvestigation`) | ❌ Not created |
| Components (`Layout`, `StatusBadge`, `StepList`, `EvidenceCard`, etc.) | ❌ Not created |
| Pages (`SubmitBugPage`, `InvestigationPage`, `ReportPage`) | ❌ Not created |
| Tests (`apiClient.test.ts`, `SubmitBugPage.test.tsx`, etc.) | ❌ Not created |
| `src/` folder structure | ❌ Does not exist |

**Bottom line:** The frontend is **spec-only**. Implementation must be generated (Antigravity) or written from scratch.

---

## 🎯 Demo-Ready Component Checklist

Based on `FRONTEND_BUILD_SPEC.md` and the demo flow, here's what **must exist** for a presentable demo:

### Must-Have (Blocking Demo)
| # | Component/File | Spec Section | Purpose |
|---|----------------|--------------|---------|
| 1 | `src/types/enums.ts` | 5.1 | All enum types (InvestigationStatus, StepStatus, etc.) |
| 2 | `src/types/investigation.ts` | 5.2 | `InvestigationCreateRequest`, `InvestigationSummary`, `InvestigationStatusResponse` |
| 3 | `src/types/report.ts` | 5.3 | `ReportResponse`, `CodeLocation`, `HistoryMatch`, `Hypothesis`, `TestRun` |
| 4 | `src/services/apiClient.ts` | 8 | Base fetch wrapper + error envelope parsing |
| 5 | `src/services/investigations.ts` | 8 | `createInvestigation`, `getInvestigation`, `getReport` |
| 6 | `src/hooks/usePolling.ts` | 9 | Generic polling hook |
| 7 | `src/hooks/useInvestigation.ts` | 9 | Investigation-specific polling |
| 8 | `src/components/Layout.tsx` | 11 | Header + nav + `<Outlet/>` |
| 9 | `src/components/StatusBadge.tsx` | 11 | Colored pill for all status enums |
| 10 | `src/components/StepList.tsx` | 11 | Ordered steps with status icons |
| 11 | `src/components/EvidenceCard.tsx` | 11 | History match card + SYNTHETIC tag |
| 12 | `src/components/SyntheticTag.tsx` | 11 | Amber "SYNTHETIC" tag |
| 13 | `src/components/ErrorBanner.tsx` | 11 | ApiError display |
| 14 | `src/components/Spinner.tsx` | 11 | Loading indicator |
| 15 | `src/pages/SubmitBugPage.tsx` | 10.1 | Bug submission form |
| 16 | `src/pages/InvestigationPage.tsx` | 10.2 | Polling status + step list + link to report |
| 17 | `src/pages/ReportPage.tsx` | 10.3 | Full evidence report |
| 18 | `src/App.tsx` | 4 | Routing + Layout |
| 19 | `src/main.tsx` | — | React entry point |
| 20 | `src/index.css` | — | Tailwind imports |

### Should-Have (Demo Polish)
| # | Component/File | Purpose |
|---|----------------|---------|
| 21 | `src/components/CodeLocationCard.tsx` | Interactive code location with file/symbol/lines |
| 22 | `src/components/HypothesisCard.tsx` | Hypothesis with status + confidence |
| 23 | `src/components/TestRunViewer.tsx` | Collapsible stdout/stderr with syntax highlight |
| 24 | `src/components/GraphView.tsx` | Iframe embed for Graphify `graph.html` |
| 25 | `src/components/MatchDiff.tsx` | Side-by-side synthetic vs current bug diff |
| 26 | `src/components/Skeleton.tsx` | Skeleton screens for loading |
| 26 | `src/components/ProgressBar.tsx` | Investigation progress bar |
| 27 | `src/components/Toast.tsx` | Toast notifications for errors |

### Nice-to-Have (Post-Demo)
| # | Component/File | Purpose |
|---|----------------|---------|
| 28 | `src/pages/DashboardPage.tsx` | Investigation list (spec section 12) |
| 29 | `src/pages/InvestigationsListPage.tsx` | List view |
| 30 | `src/pages/RepositoriesPage.tsx` | Repo management |
| 31 | `src/pages/SettingsPage.tsx` | Settings |
| 32 | `src/components/CodeEditor.tsx` | Monaco editor for code context |

---

## 📁 Required Folder Structure

```
frontend/
├─ package.json              ✅
├─ package-lock.json         ✅
├─ vite.config.ts            ✅
├─ tsconfig.json             ✅
├─ tsconfig.node.json        ✅
├─ tailwind.config.js        ✅
├─ postcss.config.js         ✅
├─ index.html                ✅
├─ .env.example              ✅
├─ eslint.config.js          ✅
├─ FRONTEND_BUILD_SPEC.md    ✅
├─ README.md                 ✅
├─ src/
│  ├─ main.tsx               ❌
│  ├─ App.tsx                ❌
│  ├─ index.css              ❌
│  ├─ vite-env.d.ts          ❌
│  ├─ types/
│  │  ├─ index.ts            ❌
│  │  ├─ enums.ts            ❌
│  │  ├─ investigation.ts    ❌
│  │  └─ report.ts           ❌
│  ├─ services/
│  │  ├─ apiClient.ts        ❌
│  │  └─ investigations.ts   ❌
│  ├─ hooks/
│  │  ├─ usePolling.ts       ❌
│  │  └─ useInvestigation.ts ❌
│  ├─ components/
│  │  ├─ Layout.tsx          ❌
│  │  ├─ StatusBadge.tsx     ❌
│  │  ├─ StepList.tsx        ❌
│  │  ├─ EvidenceCard.tsx    ❌
│  │  ├─ SyntheticTag.tsx    ❌
│  │  ├─ ErrorBanner.tsx     ❌
│  │  ├─ Spinner.tsx         ❌
│  │  ├─ CodeLocationCard.tsx❌ (polish)
│  │  ├─ HypothesisCard.tsx  ❌ (polish)
│  │  ├─ TestRunViewer.tsx   ❌ (polish)
│  │  ├─ GraphView.tsx       ❌ (polish)
│  │  ├─ MatchDiff.tsx       ❌ (polish)
│  │  ├─ Skeleton.tsx        ❌ (polish)
│  │  ├─ ProgressBar.tsx     ❌ (polish)
│  │  └─ Toast.tsx           ❌ (polish)
│  ├─ pages/
│  │  ├─ SubmitBugPage.tsx   ❌
│  │  ├─ InvestigationPage.tsx❌
│  │  └─ ReportPage.tsx      ❌
│  └─ tests/
│     ├─ apiClient.test.ts   ❌
│     ├─ SubmitBugPage.test.tsx❌
│     ├─ StepList.test.tsx   ❌
│     └─ ReportPage.test.tsx ❌
└─ node_modules/             ✅
```

---

## 🔧 Implementation Approach Options

### Option A: Antigravity Generation (Recommended)
- Hand `FRONTEND_BUILD_SPEC.md` to Antigravity
- It generates the full `src/` structure with all types, services, hooks, components, pages
- Member 1 reviews, adds polish components, wires Graphify iframe
- **Fastest path to demo-ready**

### Option B: Manual Implementation
- Write each file manually following the spec
- More control, slower
- Only if Antigravity unavailable

### Option C: Hybrid
- Antigravity for boilerplate (types, services, hooks, basic components/pages)
- Manual for polish components (GraphView, MatchDiff, TestRunViewer, etc.)

---

## 📋 Task Distribution for 4 Members (Final Day + Next)

### Member 1 (Frontend Lead) — Owns All Frontend Tasks
| Task | Files | Priority |
|------|-------|----------|
| Generate base app from spec | All `src/` files via Antigravity | P0 |
| Review generated code, fix TypeScript errors | All `src/` | P0 |
| Add polish components (GraphView, MatchDiff, TestRunViewer, CodeLocationCard, HypothesisCard) | 5 new components | P1 |
| Add loading skeletons, progress bar, toast notifications | 3 new components | P1 |
| Write component tests | `src/tests/` | P1 |
| Wire `VITE_API_BASE_URL`, verify CORS | `.env.example`, `vite.config.ts` | P0 |

### Member 2 (Backend + AI Lead) — Supports Frontend Integration
| Task | Files | Priority |
|------|-------|----------|
| Ensure `/api/v1/health` returns correct shape | `backend/app/main.py` (done) | P0 |
| Ensure `GET /investigations/{id}` returns steps with timestamps | `backend/app/services/investigation_service.py` | P0 |
| Ensure `GET /investigations/{id}/report` includes `code_locations` with Graphify data | `backend/app/services/investigation_service.py` + `code_intelligence/localization.py` | P0 |
| Background workflow + step transitions (RUNNING → DONE) | `backend/app/core/state.py`, `investigation_service.py` | P0 |
| LangGraph workflow compilation | `ai/workflows/state.py`, `nodes.py`, `investigation_graph.py` | P0 |

### Member 3 (Retrieval + DB Lead) — Data for Frontend
| Task | Files | Priority |
|------|-------|----------|
| Load seeds into SQLite (demo) | `scripts/load_seeds.py`, `database/seeds/` | P0 |
| Wire retrieval service → workflow node | `retrieval/service.py` → `ai/workflows/nodes.py` | P0 |
| Ensure `HistoryMatch.affected_files` populated for Graphify hints | `retrieval/indexing/enrichment.py` | P1 |
| Verify hybrid search returns results for BL-001 | `retrieval/hybrid_search/search.py` | P0 |

### Member 4 (Code Intelligence Lead) — Code Evidence for Frontend
| Task | Files | Priority |
|------|-------|----------|
| Test runner (allow-list + subprocess) | `code_intelligence/test_runner/runner.py`, `allowlist.py` | P0 |
| Evidence extraction → `CodeEvidence` | `code_intelligence/evidence/extract.py` | P1 |
| Graphify adapter → agent integration | `code_intelligence/graph/graphify_adapter.py` → `ai/workflows/nodes.py` | P0 |
| Verify BL-001 → `blueprints.py`/`register_blueprint` top-1 | `code_intelligence/symbols/localize.py` | P0 (done) |

---

## ✂️ Cut vs Stay Decision Matrix

| Feature | Demo Impact | Effort | Decision |
|---------|-------------|--------|----------|
| Bug submit form | **Critical** | Low | **STAY** |
| Investigation status polling | **Critical** | Low | **STAY** |
| Report page (all sections) | **Critical** | Medium | **STAY** |
| Code locations with file/symbol/lines | **Critical** | Low (done) | **STAY** |
| History matches with SYNTHETIC tag | **Critical** | Low | **STAY** |
| Hypotheses + facts + unknowns | **Critical** | Low | **STAY** |
| Limitations (always visible) | **Critical** | Low | **STAY** |
| Graphify `graph.html` iframe | **High** | Low | **STAY** (Option B) |
| Side-by-side match diff | **Medium** | Medium | **STAY** |
| Test run output viewer | **Medium** | Medium | **STAY** |
| Interactive code location (click → context) | **Medium** | Medium | **STAY** |
| Skeleton screens | **Low** | Low | **STAY** |
| Progress bar | **Low** | Low | **STAY** |
| Toast notifications | **Low** | Low | **STAY** |
| Dashboard/Investigations list | **Low** | Medium | **CUT** (demo uses direct link) |
| Repositories page | **None** | Medium | **CUT** |
| Settings page | **None** | Medium | **CUT** |
| Monaco code editor embed | **Low** | High | **CUT** |
| Authentication | **None** | High | **CUT** |
| Review decisions (write) | **None** | Medium | **CUT** (read-only demo) |

---

## 📅 Final 2-Day Sprint Plan

### Day 1 (Today) — Foundation
| Time | Member 1 | Member 2 | Member 3 | Member 4 |
|------|----------|----------|----------|----------|
| AM | Run Antigravity on spec → review generated code | LangGraph workflow compilation (`state.py`, `nodes.py`, compile `StateGraph`) | Load seeds into SQLite | Test runner implementation |
| PM | Fix TS errors, wire API client/hooks | Background workflow + step transitions | Wire retrieval → workflow node | Graphify adapter → agent integration |
| E2E | `npm run build` passes | `GET /investigations/{id}` returns steps | Retrieval returns matches for BL-001 | Test runner executes pytest |

### Day 2 (Tomorrow) — Integration & Polish
| Time | Member 1 | Member 2 | Member 3 | Member 4 |
|------|----------|----------|----------|----------|
| AM | ReportPage with all sections | Ensure report includes code_locations + history_matches | Verify retrieval feeds workflow | Evidence extraction |
| PM | Polish components (GraphView, MatchDiff, TestRunViewer) | Background execution + polling works | Hybrid search verified | Evidence feeds report |
| E2E | Full demo flow works | Full demo flow works | Full demo flow works | Full demo flow works |

---

## 🚀 Next Actions (Right Now)

1. **Member 1:** Run Antigravity on `frontend/FRONTEND_BUILD_SPEC.md` → generates `src/`
2. **Member 2:** Start LangGraph compilation (`ai/workflows/state.py`, `nodes.py`, compile)
3. **Member 3:** Run `scripts/load_seeds.py` (load seeds into SQLite)
4. **Member 4:** Implement `code_intelligence/test_runner/runner.py` + `allowlist.py`

**Want me to start on any of these?** I can begin with LangGraph compilation (Member 2) since it's the critical path blocker.