# Stitch-First Frontend Rebuild Plan (Phase 0 — awaiting approval)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (or subagent-driven-development if chosen at review) to implement task-by-task after approval. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Rebuild the frontend presentation layer Stitch-first (Bauhaus/light per `DESIGN.md` + 5 screens) with real backend contracts and zero fabricated data. **No code changes until this plan is approved.**

**Architecture:** Light theme tokens replace dark globally; DOM+SVG fixed 7-stage canvas replaces ReactFlow (single canvas implementation); shared light primitives; existing API client/types/hooks/polling retained; route map simplified to Stitch nav.

**Tech Stack:** React 18, Vite 5, TS strict, Tailwind (new light tokens), react-router-dom v6, Radix Dialog, Vitest + RTL + jsdom, Playwright (mandatory visual gates). Google Fonts CDN + system-fallback stacks (no new npm deps). `reactflow` uninstalled at cleanup (zero imports remain).

**Spec:** `frontend/design/stitch_buglens_ai_dashboard_prototype/bauhaus/DESIGN.md`; all 5 `code.html` screens (fully read); `docs/backend/m2-frontend-backend-handover.md`; `docs/api/API_CONTRACTS.md`; `frontend/FRONTEND_BUILD_SPEC.md`. **Precedence:** this mission's Stitch-first decision governs theme/canvas; handover/schema govern contracts; Stitch mock data never governs live data.

## Global Constraints

- Light Bauhaus globally: paper `#f5f0e8`, card `#fff`, ink `#1a1a1a`, yellow `#ffcc00` (hover `#ffd633`), red `#e63b2e`, blue `#0055ff`, green `#10b981`, 2px black borders, brutal shadows 2/3/5/6px, radius ≤4px. Zero dark tokens remain in `src/` (audit grep pins it).
- Fonts: Space Grotesk / Inter / JetBrains Mono / Material Symbols Outlined via Google Fonts link (as Stitch); stacks fall back to system fonts; icon component hides ligature-text breakage (aria-hidden, fixed-size boxes).
- Truth rules (mission, verbatim enforced): no fabricated steps/progress/tests/logs/metrics/counts/sync/SHAs/workers/nodes/evidence; repo catalogue informational only (`SAMPLE_REPO_PATH` fixed, paths never sent); seeds labelled SYNTHETIC; 409≠404; Graphify probe+`text/html`+`allow-scripts`+retry; bounded polling + cleanup; backend files untouched; no commit/push.
- Existing `request<T>`, `VITE_API_BASE_URL`, types, envelope errors kept. No alternate fetch layers.
- Backend DOWN at audit time (HEALTH unreachable, UI shows honest NETWORK_ERROR) → Playwright e2e with real backend is BLOCKED until backend runs; error/empty states verified instead.

## Baseline evidence

`artifacts/frontend-rebuild/before/`: `overview.png`, `investigations(-v2,-v3).png`, `repositories(.png,-dialog.png)`, `submit(-v2).png`, `settings.png`, `metrics-notfound.png`, `investigation-unknown-id.png`, `report-unknown-id.png`. (Moved earlier root `p0-*.png` here; same content.)

## File retention / deletion map (approval required for deletions)

**RETAIN (no content change unless noted):** `services/apiClient.ts`, `services/investigations.ts` (+graphify helpers already added), `services/repoStore.ts`, `services/stageMapping.ts`, `hooks/usePolling.ts`, `hooks/useInvestigation.ts`, all `types/*`, `lib/utils.ts`, `tests/setup.ts`, `tests/apiClient.test.ts`, `tests/repoStore.test.ts`, `tests/stageMapping.test.ts`, `tests/SubmitBugPage.test.tsx`, `tests/ReportPage.test.tsx` (update with restyles), `tests/GraphView.test.tsx`, `tests/RepositoriesPage.test.tsx` (update), `main.tsx`, `App.tsx` (route edits only).
**REBUILD (visual rewrite, logic kept):** `tailwind.config.js`, `index.css`, `index.html` (fonts/title), `components/Layout.tsx`, `components/GraphView.tsx` (probe kept, view restyled), `components/EvidenceCard.tsx`, `components/ErrorBanner.tsx`, `components/Spinner.tsx`, `components/SyntheticTag.tsx`, `components/repos/RepoCard.tsx`, `components/repos/NewRepoDialog.tsx`, all demo pages except deletions below, `pages/SettingsPage.tsx` (honest read-only), `pages/ReportsPage.tsx`, `pages/SubmitBugPage.tsx`, `pages/InvestigationsListPage.tsx`.
**REPLACE with light primitives:** `components/bauhaus/*` (dark BrutalButton/StatusPill/EmptyState/ErrorPanel → light versions; StatusBadge merged into StatusPill).
**DELETE after import check (all verified above):**
- `components/PipelineFlow.tsx` + `tests/PipelineFlow.test.tsx` (consumers InvestigationPage/CodeGraphPage both rebuilt; single DOM/SVG canvas).
- `components/StepList.tsx` + `tests/StepList.test.tsx` (subsumed by Stitch inspector + extras list).
- `components/StatusBadge.tsx` (merged into light StatusPill; consumers Dashboard/Investigation/queue/Reports all rebuilt).
- `pages/DashboardPage.tsx` + `pages/CodeGraphPage.tsx` (route map below removes both; `/` → redirect, `/graph` → redirect).
- `tests/bauhaus.test.tsx`, `tests/SubmitBugBauhaus.test.tsx` (dark markers obsolete; replaced by light equivalents).
- `reactflow` dependency (uninstall at cleanup; zero imports).
**NEW:** `components/light/*` primitives, `components/canvas/FlowCanvas.tsx`, `pages/MetricsPage.tsx` (honest panel), Stitch font links.

## Route map (proposed)

| Route | Behaviour |
|---|---|
| `/` | redirect → `/repositories` (Stitch has no dashboard) |
| `/repositories` | Stitch repos home (store-backed, strict honest contract) |
| `/submit` | Stitch-styled triage form, same schema/validation |
| `/investigations` | Stitch-styled queue over real browser history |
| `/investigations/:id` | Stitch DOM/SVG canvas + inspector |
| `/investigations/:id/report` | Stitch report hierarchy, real data only |
| `/reports` | Stitch-styled evidence list (real data) |
| `/metrics` | NEW: Stitch chrome + honest not-wired panel |
| `/settings` | Stitch settings look, read-only + honest note (no mutations) |
| `/graph`, `/test-verification`, `/integrations` | redirect → `/investigations` (cut scope; no duplicate canvases) |
| `*` | light NotFound |

## Screen-to-route comparison (condensed)

- **Repos:** sidebar+header(counter/search/status-filter/CTA)+2-col cards+empty panel+drawer+modal+footer. Real mapping: cards ← repoStore fields only; status filter DROPPED (no backend statuses); counters ← catalogue count; metric rows ← language + added-date; actions honest-disabled; drawer ← real errors only.
- **Canvas:** header(breadcrumbs+badge+elapsed-from-`created_at`+Pause-disabled+View Report)+dotted canvas+7 fixed nodes+SVG connectors(status-colored)+zoom toolbar+minimap+inspector(meta table from real timestamps; NO log stream — honest panel)+extras list+stalled banner.
- **Report:** hero(commit-copy, real pills)+hypotheses(confidence bars)+locations table+facts/unknowns+topology(Graphify probe)+history(diff only from real snippet, SYNTHETIC tags)+limitations always; Export/Re-run honest-disabled.
- **Metrics/Settings:** chrome only + honest panels; zero numbers, zero mutations.
- **Responsive:** w-64 sidebar → drawer (existing pattern, light-styled); canvas horizontal scroll; grids collapse.

## Tasks (execute only after approval)

### Task 1: Light foundation + primitives + shell
**Files:** rewrite `tailwind.config.js`, `index.css`, `index.html`; create `components/light/*` (Sidebar, PageHeader, LButton, StatusPill, inputs, cards, Empty/Loading/Error, Modal, dot-grid utils); rewire `App.tsx` routes+redirects.
**Acceptance:** tokens grep shows zero `#060a0a/#00ff88`; primitives tests GREEN; Playwright shell screenshot ≈ Stitch chrome. **Checkpoint: human visual review here.**
- [ ] Tests first, implement, `vitest run <files>`, `tsc -b`, Playwright shell + `/repositories` empty-state screenshot.

### Task 2: Repositories (Stitch 1:1, honest)
**Files:** rebuild `repos/RepoCard.tsx`, `repos/NewRepoDialog.tsx`, `pages/RepositoriesPage.tsx` (drop status filter per mapping).
**Acceptance:** card-absence test (`files indexed|sync|SHA|Indexing…` zero), seed/corrupt/private-mode tests, dialog validation, search/counter, Playwright create-persist + screenshot.
- [ ] Tests, implement, focused vitest, Playwright interactions + screenshot.

### Task 3: Submit triage (same contract, Stitch form)
**Files:** rebuild `pages/SubmitBugPage.tsx`.
**Acceptance:** existing 3 contract tests GREEN + Stitch markers; Playwright validation-error screenshot; real POST only against live backend (BLOCKED while backend down).
- [ ] Tests, implement, focused vitest, Playwright screenshot.

### Task 4: Queue + canvas + inspector (DOM/SVG)
**Files:** rebuild `InvestigationsListPage.tsx`, `InvestigationPage.tsx`; create `components/canvas/FlowCanvas.tsx`; delete `PipelineFlow.tsx`, `StepList.tsx` (+tests) after rewire.
**Acceptance:** mapping tests GREEN (all planner phrasings, extras fallback); 7 nodes render; click+keyboard select; zoom; inspector real-data-only; stalled banner; error-state screenshots; Playwright full walkthrough.
- [ ] Tests, implement, focused vitest, Playwright + screenshots.

### Task 5: Reports + Graphify
**Files:** rebuild `ReportPage.tsx`, `ReportsPage.tsx`, `GraphView.tsx` view, `EvidenceCard.tsx`.
**Acceptance:** 409-vs-404 tests GREEN; probe/sandbox/retry tests GREEN; honest empty states; Playwright report + unavailable-graph screenshots.
- [ ] Tests, implement, focused vitest, Playwright + screenshots.

### Task 6: Metrics/Settings/routes/cleanup + gates
**Files:** create `MetricsPage.tsx`; honest `SettingsPage.tsx`; `App.tsx` redirects; delete Dashboard/CodeGraphPage/StatusBadge/bauhaus-dark leftovers; uninstall `reactflow`; dark-token + mock-string audit greps (zero).
**Acceptance:** full `vitest run`, `tsc -b`, `npm run build`, `npm run lint` green; desktop+mobile Playwright walkthrough all routes; after-screenshots beside before-screenshots.
- [ ] Implement, full gates, Playwright walkthrough + screenshots.

## Backend blockers (BLOCKED BY BACKEND until delivered)

Graphify route; background worker + persisted transitions; test-run wiring; BL-001 seed verify; keyword verification. Frontend shows honest pending/unavailable; nothing mocked.

## Status log

- 2026-10-16 Phase 0: tree audited (17 modified + 15 new frontend files, plan docs, design refs; pre-existing untracked preserved); dev server restarted (`npm run dev`, PID 10892, :5173 200); backend DOWN (honest NETWORK_ERROR in UI); baselines captured; import map + deletion map built; Stitch sources fully read. Awaiting plan approval — zero application edits made in this phase.
