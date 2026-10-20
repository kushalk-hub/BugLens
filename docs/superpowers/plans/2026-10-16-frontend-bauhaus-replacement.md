# Frontend Replacement Plan (Corrected per Review Verdict 2026-10-16)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace all frontend page visuals with the Stitch layout/interaction system while RETAINING the approved dark theme and real-backend demo path (submit → canvas → report).

**Architecture:** Dark theme stays (`#060a0a`, `#00ff88`, Inter + JetBrains Mono, lucide icons). Stitch contributes layout anatomy (repo grid/cards, 7-node canvas + inspector drawer, report sections, modal fields) and interactions (press-down buttons adapted to dark tokens, collapsible panels, ⌘K search, live counter). ReactFlow 11 stays for the pipeline canvas. Every Stitch mock string is replaced with real API data or an honest state.

**Tech Stack:** React 18, Vite 5, TypeScript strict, Tailwind (existing dark tokens + one sanctioned purple CTA), react-router-dom v6, reactflow@11 (installed), Radix Dialog (installed), Vitest + RTL + jsdom. No new dependencies, no new fonts.

**Spec:** `frontend/design/stitch_buglens_ai_dashboard_prototype/*_bauhaus/code.html` (layout/interaction source only — colors/fonts/icons NOT carried over); `docs/frontend/buglens-demo-frontend-implementation-plan.md` (theme/canvas/routes authority — OVERRIDES this plan on conflict); `docs/backend/m2-frontend-backend-handover.md` + `docs/api/API_CONTRACTS.md` + `frontend/FRONTEND_BUILD_SPEC.md` §§5–8 (contract authority).

## Global Constraints

- Dark theme RETAINED globally: bg `#060a0a`, surfaces/card/hover, accent `#00ff88`, status palette, Inter + JetBrains Mono, lucide icons. No light-theme colors, no Space Grotesk, no Material Symbols, no Google Fonts additions.
- Stitch layout/interactions adopted: repo card anatomy (header/body-metrics/footer-actions), 7 fixed canvas nodes + inspector drawer + zoom toolbar + minimap, report section order (hero → hypotheses → locations → facts/unknowns → tests → graph → limitations), modal field order (name/path/description/language), press-down button micro-interaction adapted to dark tokens, ⌘K + `/` search shortcuts, collapsible empty-state panel.
- No fabrication, ever: durations only from real timestamps; no fake steps, logs, test output, graph content, metrics numbers, worker pods, indexing progress, file counts, sync times, or SHAs. Test-only fixtures stay inside `src/tests/`.
- Repository cards render ONLY localStorage fields (`name, path, description, language, synthetic, createdAt`); seeds tagged SYNTHETIC; everything backend-implied (status pills, counts, sync, SHA, progress, queue slots, log streams) is OMITTED, and actions are honest-disabled.
- API via existing `request<T>` + `VITE_API_BASE_URL` (`/api/v1` exactly once); repo-card paths never sent; enums UPPERCASE exact (QUEUED/LOCKED → PENDING text).
- Graphify: `fetch()` probe + `text/html` gate; 150s abort; `sandbox="allow-scripts"`; unavailable/retry state. Report `409` (auto-retry ≤40×1500ms) distinct from `404`.
- Keep existing route structure; `/graph` = pipeline-canvas host (approved §7). No backend/schema changes. No commits/pushes without explicit request.

## Corrected decisions (review verdict — binding)

- **D1 — Dark theme retained; Stitch layout + interactions adopted.** No global theme rewrite.
- **D2 — Existing route structure kept.** No page deletions. `/` keeps Dashboard (restyled); cut pages keep mounted with honest unavailable panels.
- **D3 — `/metrics` content, Settings actions stay CUT.** If those pages lack honest panels, add minimal ones; no telemetry numbers, no settings writes.
- **D4 — Cut-scope buttons (Export Patch/PR, Re-run Verification, Browse, Re-index, View logs, Pause) render honest-disabled with reason, preserving layout.**
- **D5 — No new fonts or icon sets.** lucide-react + Inter/JetBrains Mono retained (offline-safe).
- **D6 — ReactFlow 11 retained for the 7-stage canvas; `/graph` hosts the pipeline canvas** (`?investigation=<id>` → most-recent → empty state); CodeGraphPage loses ALL fabricated nodes.
- **D7 — Strict repo-card contract** (see above; enforced by test).
- **D8 — Inspector has NO log section** (backend exposes no per-step log stream); Stitch mock log lines deleted, honest "No details available yet" used.

## Review Focus

- Corrupt `buglens.repos.v1` must render honest empty state, not crash.
- Private-mode localStorage throw must not break any page.
- Graphify JSON error must never reach iframe `src`.
- `409` vs `404` never conflated.
- Repo cards must contain zero indexing/file-count/sync/SHA content — audit grep pins this.
- Each line gets its pinning test in the owning task below.

---

### Task 1: Shared dark-Stitch primitives

**Files:**
- Modify: `frontend/src/components/Layout.tsx` (Stitch sidebar anatomy in dark tokens: logo block, 5-section nav w/ active pill, profile footer, mobile drawer kept), `frontend/src/index.css` (add press-down utilities, keep dark system)
- Create: `frontend/src/components/bauhaus/BrutalButton.tsx` (dark-adapted press-down), `StatusPill.tsx` (dark status tones), `EmptyState.tsx`, `ErrorPanel.tsx`
- Keep: `ErrorBanner.tsx`, `Spinner.tsx`, `StatusBadge.tsx`, `StepList.tsx` (logic untouched; restyle only if tokens demand)
- Test: `frontend/src/tests/bauhaus.test.tsx`

**Interfaces:**
- Consumes: existing `cn`, dark Tailwind tokens (+ sanctioned purple CTA for primary New actions).
- Produces: `BrutalButton({variant:'primary-green'|'purple'|'ghost'|'red', …props})` (press-down: `active:translate + shadow-none`); `StatusPill({status})`; `EmptyState({title, body, action?})`; `ErrorPanel({error, onRetry})`.

- [ ] **Step 1: Write the failing test**

```tsx
it('renders primary CTA with press-down classes', () => {
  render(<BrutalButton variant="purple">New</BrutalButton>);
  expect(screen.getByRole('button', { name: /new/i }).className).toMatch(/active:translate/);
});
it('StatusPill renders exact status text for every StepStatus', () => { /* PENDING/RUNNING/DONE/FAILED/SKIPPED */ });
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && npx vitest run src/tests/bauhaus.test.tsx`
Expected: FAIL with "BrutalButton not defined".

- [ ] **Step 3: Implement primitives + Layout restyle + css utilities** (D1, D5; no token changes beyond purple CTA if absent — check config first).

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && npx vitest run src/tests/bauhaus.test.tsx`
Expected: PASS.

### Task 2: Repositories home (strict contract D7)

**Files:**
- Create: `frontend/src/services/repoStore.ts`, `frontend/src/components/repos/RepoCard.tsx`, `NewRepoDialog.tsx` (Radix; Stitch field order name/path/description/language)
- Modify: `frontend/src/pages/RepositoriesPage.tsx` (rewrite: header + `N repositories` counter + search w/ ⌘K + grid/list toggle + honest-disabled actions + dashed empty state)
- Test: `frontend/src/tests/repoStore.test.ts`, `frontend/src/tests/RepositoriesPage.test.tsx`

**Interfaces:**
- Consumes: Task 1 primitives.
- Produces: `RepoEntry {id, name, path, description, language, synthetic, createdAt}`; `loadRepos/saveRepos/createRepo`, `STORAGE_KEY='buglens.repos.v1'` (seed-once synthetic demos; corrupt/private-mode → `[]`; name 1–100, path 1–500, desc ≤2000).

- [ ] **Step 1: Write failing tests** (seed-once + corrupt→[] + validation; page renders ONLY allowed fields — assert absence of `/files indexed|sync|SHA|Indexed|Indexing/i`; search filters; counter text).
- [ ] **Step 2: Run to verify fail** (`npx vitest run src/tests/repoStore.test.ts src/tests/RepositoriesPage.test.tsx` → FAIL).
- [ ] **Step 3: Implement** (D7, D4; catalogue copy: selection never changes backend analysis).
- [ ] **Step 4: Run to verify pass.**

### Task 3: Triage Bug submit (dark-Stitch restyle, same contract)

**Files:**
- Modify: `frontend/src/pages/SubmitBugPage.tsx` (visual rewrite only)
- Test: existing `SubmitBugPage.test.tsx` stays green + new Bauhaus smoke test

**Interfaces:** behavior unchanged (validation table, sample loader, `201 → /investigations/:id`, envelope errors).

- [ ] **Step 1: Write failing smoke test** (dark card + primary submit + empty-submit errors).
- [ ] **Step 2: Run to verify fail.** - [ ] **Step 3: Restyle** (2px borders, mono labels, press-down submit, dark error callouts; zero logic changes).
- [ ] **Step 4: Run to verify pass** (all 4 tests).

### Task 4: Canvas + inspector + queue (ReactFlow retained, D6/D8)

**Files:**
- Create: `frontend/src/services/stageMapping.ts`, `frontend/src/components/PipelineFlow.tsx` (ReactFlow 11 read-only, 7 fixed nodes, Stitch node anatomy in dark tokens), `StageInspector.tsx`
- Modify: `frontend/src/pages/InvestigationPage.tsx` (canvas + inspector + extras + 40-poll stalled banner), `InvestigationsListPage.tsx` (dark-Stitch queue restyle), `hooks/usePolling.ts` (maxPolls + stalled), `hooks/useInvestigation.ts`, `pages/CodeGraphPage.tsx` (pipeline host, zero fabrication)
- Test: `stageMapping.test.ts`, `PipelineFlow.test.tsx` (+ jsdom ResizeObserver mock in `tests/setup.ts`, test-only)

**Interfaces:** `mapStepsToStages(steps, ctx) → {stages[7], extras}` pure keyword rules, no index fallback; Code Graph from probe/limitation only; Plan DONE only on report-200 + terminal; Tests DONE on non-empty runs.

- [ ] **Step 1: Write failing tests** (all heuristic phrasing variants incl. `investigation_graph.py:68-89` conditionals; unknown → extras; 7 nodes render; click+keyboard select).
- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement** (header breadcrumbs + `STEP n/7` badge + elapsed-from-`created_at` + Pause disabled (D4) + View Report; inspector w/o log section (D8); extras list; probe/report effects keyed to status transitions).
- [ ] **Step 4: Run to verify pass.**

### Task 5: Evidence reports (real data only)

**Files:**
- Modify: `frontend/src/pages/ReportsPage.tsx` (dark-Stitch list restyle, logic kept), `ReportPage.tsx` (section order per Stitch, dark tokens), `components/GraphView.tsx` (probe + sandbox + dark unavailable view)
- Test: `GraphView.test.tsx` (probe gates iframe, sandbox exact); extend `ReportPage.test.tsx` (409 vs 404, empty states)

**Interfaces:** hero/locations-table/hypotheses/facts/unknowns/tests/topology/history + limitations always; Export/Re-run honest-disabled (D4); `id="repository-graph"` anchor.

- [ ] **Step 1: Write failing tests.**
- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run to verify pass.**

### Task 6: Honest cut pages, no-fabrication audit, full gates

**Files:**
- Modify (only if missing honest panels — inspect first): `frontend/src/pages/SettingsPage.tsx`, `DashboardPage.tsx` (`/` keeps Dashboard), others untouched
- Verify: `Metrics` has no route/content (CUT — nothing to build); `TestVerificationPage`/`IntegrationsPage` keep mounted with honest panels if already present, else minimal honest panel
- Test: `frontend/src/tests/noFabrication.test.ts`? (grep-based audit run manually, not a unit test) — instead: manual audit greps recorded as evidence

**Interfaces:** none new.

- [ ] **Step 1: Audit greps** (must return zero in `src/`): `hireflow|BUG-4029|Sentry alert|üle|worker_mgr|pool\.py:142|files indexed|Last sync|AST Trees|Graph Ready|ulimit|LIVE AST|pod-`.
- [ ] **Step 2: Full gates**: `npx vitest run` (all green), `npx tsc -b` (0 errors), `npm run build` (clean), `npm run lint` (full, 0 warnings).
- [ ] **Step 3: `git status` review** — only intended `frontend/` changes; no backend; no commits.

## Backend integration checklist (teammate-owned, e2e blocked)

- Graphify route + 120s cap + alias; test-run wiring; background worker + persisted transitions; BL-001 seed verify; keyword-rule verification (handover §10.1).

## Risks

- Stitch screens assume indexing/telemetry backends that don't exist → every such element omitted or honest-disabled per D4/D7; audit grep (Task 6) pins it.
- ReactFlow-in-jsdom needs the test-only ResizeObserver mock (as before).

## Definition of Done

- All boxes checked; vitest + tsc + build + full lint green.
- Zero mock strings in `src/`; zero light-theme tokens; zero new dependencies.
- No backend/unrelated edits; no commits without explicit request.
- E2E walkthrough where backend exists; missing endpoints BLOCKED, never mocked.

## Status log

- 2026-10-16: prior increment fully reverted. First replacement plan written, reviewed: verdict = keep dark theme + ReactFlow + `/graph`; strict repo contract; Native execution authorized. This corrected plan implements the verdict. NO implementation until each task's tests are written first; failures reported before moving on.
- 2026-10-16: Tasks 1–6 implemented Native, test-first. Failures reported and fixed: (a) stageMapping conditional-variant expectation corrected (stack-trace step rightly consumed by execution-path rule); (b) unused `ExternalLink` import; (c) RepositoriesPage test selector collision (counter pill); (d) IntegrationsPage dead-code removal left unused imports; (e) unused eslint-disable directive. NewRepoDialog pinning test passed on first run (shipped with page; reported honestly). Gates: `npx vitest run` 12 files 42/42 PASS; `npx tsc -b` exit 0; `npm run build` clean; `npm run lint` (full) exit 0. No-fabrication grep clean (1 match = the test asserting absence). E2E BLOCKED pending backend handover. No commits.
- 2026-10-16 P0 UI-mismatch diagnosis (systematic-debugging): root cause = coverage gap, NOT serving/caching — dev server (PID 15776, `vite.js` in `D:\BugLens\frontend`) serves current code (verified new markers in served modules); `/` (DashboardPage) and `/investigations` (queue) were never visually reworked, so they rendered the old appearance. Fixed with minimal dark-Stitch restyle of both pages (mono eyebrows/numerals, press-down CTAs/rows, count pill, hover borders; zero logic changes). Playwright-verified: before/after screenshots (`p0-before-*.png` → `p0-after-dialog.png`, `p0-final-*.png`), dialog click-through, console 0 errors. Gates re-run green. No commits.
