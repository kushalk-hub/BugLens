# BugLens Demo Frontend Implementation Plan

> **PLANNING ONLY — NO IMPLEMENTATION UNTIL THE USER APPROVES THESE DOCUMENTS.** No components, routes, or styles in this plan may be coded, and no backend behavior may be changed, until explicit approval is given. Future agents: treat this file as the build order; do not start work from older plans alone.

**Purpose:** Build the Railway-inspired demo frontend (repositories home, fixed 7-stage pipeline canvas, evidence report with Graphify) against the real backend, with no guessed contracts.

**Branch/HEAD:** `feat/clean-repo-logs` @ `72f3ba4` (clean except untracked `Demo_Last_stretch.md` + `frontend/design/`).

**Audit date:** 16 October 2026. **Presentation:** 16 October 2026 (demo day).

## 0. Sources inventoried

All nine `oracle_reference/*.md` files were read (no nested folders exist):

| # | File | Date/version | Authority / decisions it contributes |
|---|---|---|---|
| 1 | `BUGLENS_DEMO_PM_DECISIONS.md` | 15 Oct 2026, "UPDATED FOR ACTUAL STATE", PM-owned | **Highest demo authority.** Vertical slice; Graphify mandatory (`graphify.html`); honest limitations; cut list (dashboard/settings/auth/toasts/skeletons, Docker, webhooks, live LLM). Stale in one place: claims "NO `frontend/src/`" at commit `889a840` — superseded by the tree at `72f3ba4` (see conflict C1). |
| 2 | `DEMO_TASK_ASSIGNMENT_REVISED.md` | 15 Oct 2026, updated | Four-member P0 table; localStorage-first repos; contract-sync order; acceptance checklist. |
| 3 | `FRONTEND_ANALYSIS_REVISED.md` | 15 Oct 2026, updated | 3-page minimum; clickable steps; GraphView mandatory; same stale `src/` claim as #1. |
| 4 | `MEMBER_1_FRONTEND_TASK.md` | 15 Oct 2026, updated | M1 P0 order (3 pages → clickable steps → Graphify → reliability); defers dashboard/settings/Monaco/tests expansion. |
| 5 | `MEMBER_2_BACKEND_AI_TASK.md` | 15 Oct 2026, updated | M2 critical path: background execution, LangGraph compile, graphify route proposal, report truthfulness. |
| 6 | `MEMBER_3_RETRIEVAL_DB_TASK.md` | 15 Oct 2026, updated | Seed loading, BL-001 match verification, `affected_files`, graceful degradation. |
| 7 | `MEMBER_4_CODE_INTELLIGENCE_GRAPHIFY_TASK.md` | 15 Oct 2026, updated | Reuse `graphify_adapter.py`; alias `graph.html`→`graphify.html`; test-runner deferral (see conflict C3). |
| 8 | `AGENT_EXECUTION_PROMPT.md` | 15 Oct 2026, updated | Agent behavior contract: inspect-first, P0-only, no fabrication, handoff format. |
| 9 | `README.md` (oracle_reference) | 15 Oct 2026 | Reference-file index (BL-001 fix + verify scripts). |

Other sources: `BugLens_Complete_Project_Context.md` (§1–5: product purpose, Milestone A demo criteria incl. real test run); `frontend/FRONTEND_BUILD_SPEC.md` (frozen types/routes); `docs/api/API_CONTRACTS.md` (§1–9); shared `bauhaus/DESIGN.md` + all 5 Stitch `code.html` screens (no per-screen design files exist — confirmed); full `frontend/src` tree (38 ts/tsx files); backend routes/services/tests listed in the handover.

**Conflicts recorded (not silently reconciled):**
- **C1 — `src/` existence.** Oracle #1/#3/#4 (at `889a840`) say no `frontend/src/`. Tree at `72f3ba4` has a complete `src/` (38 files, build passes). Resolution: oracle claim is stale; this plan trusts the tree. Rationale: later commits implemented the frontend.
- **C2 — Step vocabulary.** Oracle #5 and Stitch use QUEUED/LOCKED; backend contract (`shared/enums/status.py`, `API_CONTRACTS.md` §1) allows only PENDING/RUNNING/DONE/FAILED/SKIPPED. Resolution: UI maps queued/locked concepts onto PENDING (+ honest text); no new statuses without `shared/enums` change.
- **C3 — Test execution.** Oracle #7 defers the runner; project context Milestone A requires a real test run; tree already contains `test_runner/{allowlist,runner}.py` + tests. Resolution: minimum bounded flow is IN DEMO (§8); full sandbox stays CUT.
- **C4 — Graphify filename.** Docs alternate `graph.html`/`graphify.html`. Resolution: adapter emits `graph.html`; demo contract name is `graphify.html` via alias/copy at serve time (handover §3).

## 1. Demo scope matrix (final)

| Feature | Verdict | Evidence |
|---|---|---|
| Repositories home (cards, search, + New dialog) | **IN DEMO** | `RepositoriesPage.tsx` exists (cards/search) but hardcoded `DEMO_REPOS` + disclaimer → replace with localStorage store. Stitch dialog fields verified (`code.html:572-628`). |
| New-repo dialog | **IN DEMO** | Stitch fields: name/path/description/language + validation. No backend needed. |
| Fixed 7-stage pipeline canvas (read-only ReactFlow 11) | **IN DEMO** | `reactflow@11` installed; `PipelineFlow.tsx` does not exist yet — create. |
| Click stage → real section/inspector | **IN DEMO** | Routes exist; `StepList.tsx` already expandable. |
| Submit / poll / report pages | **IN DEMO** | All exist and wired. |
| Graphify `graphify.html` in report | **IN DEMO** | `GraphView.tsx` exists; adapter verified; route proposed (handover §3). |
| Bounded real test run + captured output in report | **IN DEMO** | Runner exists (`runner.py:89`, 60s timeout, allowlist); needs service wiring (handover §4). |
| Metrics/Telemetry content, Settings actions, webhooks UI, auth, Monaco, MatchDiff | **CUT** | Stitch-only; no backend; per oracle cut lists. |
| Live LLM planning, sandbox Docker, suite expansion | **CUT / LATER MVP** | Heuristic default stands. |

## 2. Seven-stage pipeline — final decision (resolves the PENDING contradiction)

**Decision: real persisted stage transitions are a P0 backend requirement (already in oracle #5's critical path).** The frontend is built for genuine progression AND for the reduced-scope fallback below. **Nothing is simulated, ever.**

- **Primary (P0):** backend persists step transitions (PENDING→RUNNING→DONE/FAILED + timestamps); frontend polls `GET /investigations/{id}` every 1500ms and renders exactly what it receives.
- **Bounded polling (both cases):** max 40 polls (~60s) per investigation view session, then a **stalled state**: amber banner "Investigation has not progressed in 60s — the backend may still be working. Refresh to keep watching." with Refresh re-arming the bound. Polling always stops on terminal status (`COMPLETED`/`FAILED`/`BLOCKED`/`NEEDS_REVIEW`) and on unmount (existing `usePolling` cleanup verified).
- **Reduced-scope fallback (PROPOSED, not approved):** if background work misses the deadline, it may be used only with explicit project-owner sign-off: sync backend returns all steps `PENDING` with report ready immediately. The UI then shows a persistent neutral banner on the investigation view: "Live progress is unavailable in this build — the report below is complete as of creation." Steps render as PENDING (truthful), report link is shown immediately. If used without approval, the demo does **not** satisfy the "observe investigation progress" acceptance criterion, and the demo script must say so. This fallback is documented, not hidden, and does not animate or fake checks.

## 3. Deterministic stage mapping (no index fallback)

Backend steps are dynamic text (`investigation_graph.py:62-91`); order is not contractually fixed. Mapping is by **stable keyword rules on `step.name`** (case-insensitive). Any step matching no rule is listed under "Additional backend steps" in the inspector — never force-mapped, never index-mapped. **Gate: M2 must verify these rules against actual planner outputs before frontend implementation starts** (step names are conditional text and may drift); unknown names keep the honest fallback.

| UI stage | Rule (first matching step wins; else state) |
|---|---|
| 1 Submit Bug | DONE when `POST /investigations` returned 201 (client-known fact). Never PENDING after creation. |
| 2 Retrieve History | First step matching /histor\|similar reports/ → that step's status verbatim. No match → PENDING + "No retrieval step reported." |
| 3 Localize Code | First step matching /code location\|associated\|execution path/ → verbatim status. No match → PENDING + honest text. |
| 4 Code Graph | **Not a backend step.** DONE when the Graphify fetch probe succeeds; PENDING while generation pending/unstarted; FAILED when the Graphify route returns an error (error text from that 503 envelope) or, on later views, when a matching `graphify:` limitation is present in the persisted report. Never sourced from the status endpoint (which carries no Graphify field). |
| 5 Plan Hypotheses | DONE only when the report fetch returned 200 AND the investigation status is terminal; an empty `hypotheses` array on a still-running investigation means pending, never complete. PENDING before report fetch. |
| 6 Run Tests | DONE when `test_runs` non-empty (badge shows outcome; a FAILED test means stage DONE with failed outcome, not stage FAILED); PENDING with "Not run" when empty; FAILED only when the runner itself errored (`TestRun.error` present). |
| 7 Evidence Report | DONE when `GET .../report` returns 200; PENDING on 404 (report locked until ready). |

Status vocabulary is exactly `StepStatus` (PENDING/RUNNING/DONE/FAILED/SKIPPED). QUEUED/LOCKED render as PENDING with explanatory text (conflict C2).

**Inspector field sources (only available fields):** status ← step.status; started/finished ← step timestamps (locale string; absent → omitted); **duration ← computed client-side** (`finished − started`, as `StepList.tsx:57` already does; absent timestamps → omitted — there is **no `step.duration` field** and none may be invented); error ← step.error; evidence line ← per-stage real data (match count, top file:symbol, test counts) or "No details available yet." Logs: backend exposes no per-step log stream — inspector shows **no log section** unless a future contract adds one (Stitch's mock log lines are explicitly excluded).

## 4. Journey, routes, Stitch audit

Journey: `/repositories` (pick/create repo) → `/submit` → 201 → `/investigations/:id` (canvas + inspector) → `/investigations/:id/report` (evidence + GraphView). Existing routes cover this; **no new frontend routes** except repurposing `/graph` (see §7).

Stitch audit: repos home (cards/search/dialog/pills/progress — take layout + fields, not example repos/stats); flow canvas (7 nodes, inspector drawer, zoom/minimap — take structure, not mock logs/workers/durations); report (tabs incl. `graphify.html` active + unavailable toggle, hypothesis/location cards — take patterns, not BUG-4029 content); metrics/settings (visual reference only — CUT functionally). No per-screen design.md files exist; shared Bauhaus `DESIGN.md` only.

## 5. Design system (adapted, confirmed)

Keep the existing dark system (`tailwind.config.js` measured: bg `#060a0a`, accent `#00ff88`, status palette, dotted-grid utility, Inter + JetBrains Mono). Take from Stitch: node-card anatomy, inspector drawer, repo grid, tab pattern. Do **not** import Bauhaus light theme (would clash with all 38 files). One sanctioned addition: purple CTA token for + New/deploy-style primary actions.

## 6. Component/file plan (no code yet)

| File | Action | Responsibility |
|---|---|---|
| `src/services/repoStore.ts` | create | Versioned localStorage CRUD (`buglens.repos.v1`), seed-once synthetic repos (tagged), corrupt/private-mode → `[]`. Sole swap point for future API. |
| `src/components/NewRepoDialog.tsx` | create | Radix Dialog; name/path/description/language; inline validation; Cancel/Create. |
| `src/pages/RepositoriesPage.tsx` | modify | Store-backed grid + search + grid/list toggle + dialog; honest disabled actions; drop banner once real entries render. |
| `src/components/PipelineFlow.tsx` | create | Read-only ReactFlow: 7 fixed nodes, status styles, click/keyboard select, mobile horizontal scroll. No add/delete/connect UI. |
| `src/pages/InvestigationPage.tsx` | modify | Host canvas + inspector; keep header/progress/`StepList`; map via §3 rules; stalled-state banner (§2). |
| `src/pages/ReportPage.tsx` | modify (small) | Keep sections; GraphView URL from agreed template; add explicit `409` branch ("Report not ready — investigation still running" + auto-retry via the poller); nothing else new. |
| `src/components/GraphView.tsx` | modify (small, P0) | Add fetch-probe before setting iframe `src`: `fetch()` URL, assign only on 200 + `text/html`, else unavailable state (150s abort aligned with server 120s cap). Current `onError`-only handling cannot catch JSON error bodies. |
| `src/pages/CodeGraphPage.tsx` | modify | Remove hardcoded demo nodes (fabrication risk); repurpose as pipeline-canvas host OR redirect — final: canvas host bound to `?investigation=`/most-recent, empty state otherwise (see §7). |
| `Layout/App/services/hooks/types` | reuse | Single base URL, envelope parsing, 1500ms poll, exact contract types. |
| `src/tests/` | extend minimally | `repoStore`, dialog, `PipelineFlow` tests in existing vitest+jsdom setup; keep 4 existing files green. |

## 7. `/graph` final decision

The hardcoded entity graph is removed from the demo path. **`/graph` becomes the pipeline-canvas view**: renders `PipelineFlow` for `?investigation=<id>`, else the most recent localStorage investigation, else an empty state ("Open an investigation to see its pipeline — [Go to investigations]"). The **Code Graph stage navigates to `/investigations/:id/report#repository-graph`** (report anchor on the GraphView section), not to `/graph`. Rationale: stage→evidence (not stage→tool), one canvas implementation, no mock data anywhere in demo routes. M2 impact: none (no new routes).

## 8. Data, polling, storage, report rules

- Types mirror `shared/api_contracts/models.py` exactly; new frontend-only `RepoEntry` type lives in `repoStore.ts`.
- Field map: badges ← statuses; `StepList` ← `steps[]`; `EvidenceCard`+`SyntheticTag` ← `history_matches[]`; locations ← `code_locations[]`; `TestRunItem` ← `test_runs[]` (empty → "No tests were run"); `GraphView.src` ← agreed URL or `null` → unavailable.
- Polling §2 bounds; `usePolling` single-flight + cleanup already correct.
- localStorage: `buglens.repos.v1` → `RepoEntry[]`; seed once; corrupt → `[]` + empty state (same pattern as existing `rememberInvestigation`).
- **Repository catalogue is informational only:** selecting or creating a repo card does not change the backend analysis/test target (fixed by `SAMPLE_REPO_PATH` server config). UI copy must not imply otherwise; card paths are never sent to any endpoint.
- Report: render only returned fields; `[]` → named empty states; `409` → "Report not ready — still running" + auto-retry (distinct from 404 unknown id); limitations always visible; `synthetic` → tag; test output only from real `test_runs`.

## 9. Tests, gates, order, cut order

Gates: `tsc -b` zero errors; `npm run build` clean; `vitest` green; eslint clean; walkthrough (submit BL-001 → steps → locations → graph state → limitations).
Order: store+dialog → repos page → canvas+inspector → report URL verify → tests → rehearsal. Cut order: dialog polish → minimap → extra tests. Never cut submit/poll/report/Graphify-state/limitations. Out-of-scope nav: keep mounted, render honest unavailable panels.

```mermaid
sequenceDiagram
  actor User
  participant FE as Frontend
  participant API as FastAPI /api/v1
  participant SVC as Investigation service
  participant BG as Background worker
  participant CI as Code intelligence
  User->>FE: Submit bug
  FE->>API: POST /investigations
  API->>SVC: validate + persist record
  API-->>FE: 201 {id}, returns immediately
  Note over API,FE: nothing else runs in-request
  API->>BG: hand off investigation
  loop stages: retrieve → localize → graphify → test → verify
    BG->>CI: localize + run_tests (SAMPLE_REPO_PATH)
    BG->>SVC: persist step transitions, test runs, errors
  end
  BG->>SVC: persist final report state
  loop poll 1500ms, max 40
    FE->>API: GET /investigations/{id}
    API-->>FE: status + steps
  end
  FE->>API: GET .../report + graphify check
  API-->>FE: evidence + limitations + HTML-or-error
```
