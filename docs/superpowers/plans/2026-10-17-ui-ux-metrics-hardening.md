# UI/UX Hardening + Real Metrics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace every fabricated/zombie UI element with honest, working data and fix the audited UX defects (table layout, canvas clipping, sidebar, demo cards, topology panel, console noise).

**Architecture:** Backend gains exactly one new endpoint (`GET /api/v1/metrics`) computed in Python from the existing repositories (no new schema, no new table). Frontend changes are component-local: ReportPage (badges, table, topology), MetricsPage (real data), Sidebar (collapse), FlowCanvas (fit-to-view), repoStore/RepositoriesPage (one demo card), InvestigationPage (no report poll while running).

**Tech Stack:** FastAPI + Pydantic v2 (shared contracts), React 18 + Vite + Tailwind (brutalist `light/` design system), Vitest + @testing-library, pytest.

**Spec:** Approved audit findings (this session) — user approved all items P0–P7 plus "new GET /api/v1/metrics". The **"make the failing pytest pass" item is deferred**: see Appendix A (requires user review before any sample_repo change).

## Global Constraints

- Error envelope `{ "error": { "code", "message", "details" } }` for all non-2xx (repo rule).
- Never fabricate results — every rendered number must come from the API or honest static copy (repo rule).
- New endpoint → handler in `backend/app/api/v1/` + model in `shared/api_contracts/models.py` + update `docs/api/API_CONTRACTS.md` (repo rule).
- Enums imported from `shared/enums/status.py` only (repo rule).
- Backend tests must be hermetic: `backend/tests/conftest.py` already mocks `search_evidence` and deletes `SAMPLE_REPO_PATH`; run suites with `$env:LLM_PROVIDER='heuristic'`.
- Frontend uses the `light/` brutalist system (`MaterialIcon`, `StatusPill`, `Panels`, Tailwind, black 2px borders, `#ffcc00` yellow).
- Staging check after code tasks: rebuild images with `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build` and re-verify via Playwright screenshots.

## Review Focus

1. **Empty/clean metrics** — a fresh database must render honest zero states ("No investigations yet"), never `NaN`/crash. Pinned in Task 4 test `test_metrics_response_empty_database` and Task 5 test rendering the zero state.
2. **All-fail pytest output** — `2 failed, 1 warning in 0.42s` (no `passed` token) must parse as `failed=2, passed=0`; pinned in Task 2 `test_parse_pytest_summary_all_failed`.
3. **Narrow viewport (laptop 1366px)** — collapsed sidebar and fit-to-view canvas must show all 7 stages without horizontal clipping; visually verified in final staging pass.
4. **Report poll while RUNNING** — must not issue `GET .../report` before terminal status (Task 1); regression: no console `409` entries in the final Playwright pass.
5. **Blank localStorage** — first-visit Repositories page must show exactly one synthetic demo card; pinned in Task 8 updated `repoStore.test.ts`.

---

### Task 1: Stop polling the report while the investigation runs (P7)

**Files:**
- Modify: `frontend/src/pages/InvestigationPage.tsx:177-211`

**Interfaces:**
- Consumes: existing `isTerminal` boolean (already computed at line ~178).
- Produces: report fetch only fires when `isTerminal` is true — P4 metrics/canvas tasks unaffected.

- [ ] **Step 1: Edit the report-fetch effect guard** — change the effect condition from `[investigationId, statusKey, isTerminal]` semantics to: skip entirely (`return;`) when `!isTerminal`, keeping the existing `cancelled` cleanup. The `investigationId` dependency stays; `statusKey`/`isTerminal` remain triggers so the fetch fires when the status turns terminal.
- [ ] **Step 2: Verify in the running dev build** — hard to unit-test a browser console; verified in the final staging pass (Task 10 Step 4): start a new investigation and confirm **zero** `409` console entries during the run.
- [ ] **Step 3: Run frontend tests** — `cd frontend && npm test`; all 56 must stay green (no test couples to the premature poll).

### Task 2: Honest pytest counts + remove fabricated report badges (P0)

**Files:**
- Modify: `code_intelligence/test_runner/runner.py` (extract `_parse_pytest_summary`, use it in `run_tests`)
- Modify: `frontend/src/pages/ReportPage.tsx:282-286` (delete `P0 CRITICAL` + `SUBSYSTEM: ASYNC_POOL` spans)
- Test: `code_intelligence/tests/test_runner.py`

**Interfaces:**
- Produces: `_parse_pytest_summary(stdout: str) -> tuple[int | None, int | None, int | None]` (passed, failed, skipped) — `None` means "not present in output". `ReportPage` test-run cards keep reading `run.passed ?? '-'` etc.; the parser now supplies real numbers for all-fail output.

- [ ] **Step 1: Write the failing tests** in `code_intelligence/tests/test_runner.py`:

```python
from code_intelligence.test_runner.runner import _parse_pytest_summary

def test_parse_pytest_summary_all_failed():
    out = "FF                                                     [100%]\n=== FAILURES ===\n2 failed, 1 warning in 0.42s\n"
    assert _parse_pytest_summary(out) == (0, 2, 0)

def test_parse_pytest_summary_mixed():
    out = "...F.s\n5 passed, 1 failed, 1 skipped in 0.10s\n"
    assert _parse_pytest_summary(out) == (5, 1, 1)

def test_parse_pytest_summary_no_summary_line():
    assert _parse_pytest_summary("nothing useful") == (None, None, None)
```

- [ ] **Step 2: Run to verify they fail** — `$env:LLM_PROVIDER='heuristic'; .\.venv\Scripts\python.exe -m pytest code_intelligence/tests/test_runner.py::test_parse_pytest_summary_all_failed -v` → ImportError (function does not exist).
- [ ] **Step 3: Implement `_parse_pytest_summary`** — regex the last pytest summary line: `(?P<p>\d+) passed`, `(?P<f>\d+) failed`, `(?P<s>\d+) skipped` searched independently; a count token absent → `None`, except `failed` which defaults to `0` whenever a summary line (pattern `[.,]?\s*\d+ failed.*in .*s` or `all passed|N passed`) matched with only `passed` present. In `run_tests`, replace the single inline regex with this helper; map `None` → leave the field `None` (UI already renders `-`).
- [ ] **Step 4: Run full runner test file** — all existing + 3 new tests PASS.
- [ ] **Step 5: Remove the fabricated badges** from `ReportPage.tsx` — delete both hardcoded spans (lines ~284-285). Leave surrounding status chips (real `NEEDS_REVIEW`/`PENDING` Pill components) untouched.
- [ ] **Step 6: Rebuild + run frontend tests** — `npm test` green; `grep -c "CRITICAL" frontend/src/pages/ReportPage.tsx` → `0`.
- [ ] **Step 7: Commit** — both files, conventional commit `fix(test-runner): parse all-fail pytest summaries; drop fabricated report badges`.

### Task 3: `GET /api/v1/metrics` — real aggregated counts (P1 backend)

**Files:**
- Create: `backend/app/api/v1/metrics.py`
- Modify: `backend/app/main.py` (include router ~line where others are included)
- Modify: `backend/app/repositories/investigation_repository.py` (add `list_records()` to abstract + both implementations)
- Modify: `backend/app/services/metrics_service.py` (new)
- Modify: `shared/api_contracts/models.py` (add `MetricsResponse`)
- Modify: `docs/api/API_CONTRACTS.md` (new section)
- Test: `backend/tests/test_metrics_api.py`

**Interfaces:**
- Consumes: `InvestigationRecord` fields `id, status, created_at, updated_at`; `repository.get_test_runs(id)`.
- Produces:
  - `list_records() -> list[InvestigationRecord]` on every `InvestigationRepository`.
  - `build_metrics(repository: InvestigationRepository) -> MetricsResponse` (function classmethod-free, plain function).
  - `MetricsResponse` (Pydantic): `total: int`, `by_status: dict[str, int]`, `test_outcomes: dict[str, int]`, `avg_duration_ms: int | None` (mean of COMPLETED records' `updated_at - created_at`, rounded).
  - HTTP contract: `GET /api/v1/metrics` → 200 `MetricsResponse`, never 4xx/5xx on empty DB.

- [ ] **Step 1: Write the failing tests** in `backend/tests/test_metrics_api.py`:

```python
def test_metrics_counts_statuses_and_outcomes(client, repository):
    # create 2 via API (background thread runs; use monkeypatched heuristic path)
    client.post("/api/v1/investigations", json={"title": "A", "description": "a"})
    client.post("/api/v1/investigations", json={"title": "B", "description": "b"})
    r = client.get("/api/v1/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 2
    assert sum(body["by_status"].values()) == body["total"]

def test_metrics_response_empty_database(client):
    r = client.get("/api/v1/metrics")
    assert r.status_code == 200
    assert r.json()["total"] == 0 and r.json()["avg_duration_ms"] is None
```

(Note: conftest's in-memory repo override + mocked evidence make these hermetic; both POSTs complete fast with heuristic planner.)
- [ ] **Step 2: Run to verify FAIL** (404 — route missing).
- [ ] **Step 3: Implement** — `MetricsResponse` in `shared/api_contracts/models.py`; `list_records()` in both repos (Postgres: `SELECT` the columns into `InvestigationRecord`s to mirror `get()`); `metrics_service.build_metrics` aggregates statuses + per-investigation `TestRun.outcome` values + avg duration of COMPLETED with both timestamps; thin router `backend/app/api/v1/metrics.py` (`@router.get("/metrics", response_model=MetricsResponse)`), include in `main.py`.
- [ ] **Step 4: Update `docs/api/API_CONTRACTS.md`** — add §`GET /api/v1/metrics` with the exact `MetricsResponse` shape + honest-zero-state note.
- [ ] **Step 5: Run** — `pytest backend/tests -q` all green (33 + new).
- [ ] **Step 6: Commit** — `feat(backend): add GET /api/v1/metrics aggregated endpoint (contract + docs)`.

### Task 4: MetricsPage renders real data (P1 frontend)

**Files:**
- Modify: `frontend/src/services/metrics.ts` (new — thin `request('/metrics')` wrapper)
- Modify: `frontend/src/pages/MetricsPage.tsx` (replace static EmptyState)
- Test: `frontend/src/tests/MetricsPage.test.tsx` (new)

**Interfaces:**
- Consumes: Task 3 endpoint via `apiClient.request<T>()` — typed as `MetricsResponse` (dup-lite local interface in `@/types` matching the shared model).
- Produces: `getMetrics(): Promise<MetricsResponse>`.

- [ ] **Step 1: Write the failing test** — mock `apiClient.request` (pattern from existing `apiClient.test.ts`) returning `{total: 3, by_status: {COMPLETED: 2, FAILED: 1}, test_outcomes: {FAILED: 2}, avg_duration_ms: 42000}`; assert page renders "3", "COMPLETED: 2", "FAILED: 1" (case-insensitive text match), and a `Refresh` button that is enabled.
- [ ] **Step 2: Run to verify FAIL.**
- [ ] **Step 3: Implement MetricsPage** — `useEffect` fetch + loading spinner; stat cards per `by_status` entry (honest zero counts shown); `avg_duration_ms` formatted (`s` when < 60_000 else `m`); empty DB → `EmptyState` variant with copy "No investigations yet — run one from Submit"; fetch error → existing `ErrorBanner`. Keep the fabrication-free rule: only API numbers.
- [ ] **Step 4: Run** — `npm test` green.
- [ ] **Step 5: Commit** — `feat(frontend): wire MetricsPage to real /metrics endpoint`.

### Task 5: Flagged Source Locations table layout (P2)

**Files:**
- Modify: `frontend/src/pages/ReportPage.tsx:344-399` (table block only)

- [ ] **Step 1: Rework the table** — outer `<div className="overflow-x-auto">` stays; add `table-fixed` and give columns explicit rationale: `Path w-[30%] break-all`, `Symbol w-[22%] break-words`, `Lines w-[10%] whitespace-nowrap`, `Reason w-[38%] whitespace-normal break-words` (move Reason's `font-semibold` → `font-body` for readability, keep mono for path/symbol). `th` classes match `td` widths.
- [ ] **Step 2: Verify visually** — staging pass screenshot of the live report page: Reason text fully readable without clipping at 1366px and 1920px widths.
- [ ] **Step 3: Run frontend tests** (table markup may be asserted in existing `light-report.test.tsx` — keep it green or update its selectors minimally).
- [ ] **Step 4: Commit** — `fix(frontend): Flagged Source Locations table wraps long reasons`.

### Task 6: Collapsible sidebar (P3)

**Files:**
- Modify: `frontend/src/components/light/Sidebar.tsx` (accept + render collapsed state, toggle button)
- Modify: `frontend/src/components/light/AppShell.tsx` (own the state, pass props)
- Test: extend `frontend/src/tests/light.test.tsx`

**Interfaces:**
- Produces: `<Sidebar active collapsed onToggle />`; width `w-64` ↔ `w-16`; localStorage key `buglens.sidebar-collapsed` = `"1"`.

- [ ] **Step 1: Write the failing test** — render AppShell (route-light wrapper already used in `light.test.tsx`), click a toggle button (`aria-label="Collapse sidebar"`), assert nav labels (`BugLens` wordmark, `Repositories` text) are removed / `aria-hidden` and the icon rail is present; reload-mock localStorage default expanded.
- [ ] **Step 2: Run to verify FAIL.**
- [ ] **Step 3: Implement** — local state in AppShell initialized from localStorage; Sidebar: when collapsed hide `BugLens` wordmark + version chip + footer text, show only the "B" tile; NavLinks render `MaterialIcon` only with `title={item.label}`; toggle button (ChevronLeft/Right icon pair) top-right of header. Persist on every toggle.
- [ ] **Step 4: Run** — `npm test` green.
- [ ] **Step 5: Commit** — `feat(frontend): collapsible sidebar with persisted preference`.

### Task 7: Canvas fit-to-view (P4)

**Files:**
- Modify: `frontend/src/components/canvas/FlowCanvas.tsx`
- Test: extend/create `frontend/src/tests/flowCanvas.test.tsx`

**Interfaces:**
- Produces: pure helper `fitScale(artboardWidth: number, containerWidth: number) -> number` (clamp 0.35–1.3, floor to 2 decimals) exported from FlowCanvas; auto-fit runs on mount + window resize; "Fit" button between existing zoom − / + buttons.

- [ ] **Step 1: Write the failing test** — `expect(fitScale(1720, 1100)).toBeLessThan(1)`; `fitScale(1720, 1900) === 1` (never upscale beyond 1); clamp tests at extremes.
- [ ] **Step 2: Run to verify FAIL.**
- [ ] **Step 3: Implement** — measure wrapper via `ResizeObserver` (guard `typeof ResizeObserver !== 'undefined'` for jsdom), set `scale` to fit so `POSITIONS.report.x + NODE_W + 30` fits; add Fit button; keep manual zoom thereafter (manual zoom disables auto-fit until next resize to fit width).
- [ ] **Step 4: Run** — `npm test` green.
- [ ] **Step 5: Verify visually** — 7 stage cards all inside viewport on load at 1366px; screenshot archived.
- [ ] **Step 6: Commit** — `feat(frontend): canvas auto fit-to-view + Fit button`.

### Task 8: One honest demo card on Repositories (P5)

**Files:**
- Modify: `frontend/src/services/repoStore.ts` (`seedRepos()` returns **one** entry)
- Modify: `frontend/src/pages/RepositoriesPage.tsx` (empty message copy if needed after index change) and `frontend/src/components/repos/RepoCard.tsx` (replace disabled `Re-index`/`Browse files` buttons with a single muted note "Catalogue only — paths are never sent to the backend")
- Test: `frontend/src/tests/repoStore.test.ts`

- [ ] **Step 1: Update the test** — first-visit expectation: exactly 1 entry, `synthetic === true`, name contains "demo corpus".
- [ ] **Step 2: Run to verify FAIL** (currently 2 entries).
- [ ] **Step 3: Implement seed change + card note** — seed entry: `name: 'BugLens demo corpus (demo)'`, `path: 'sample_repo'`, description mentions BL-001 walkthrough.
- [ ] **Step 4: Run** — `npm test` green.
- [ ] **Step 5: Verify visually** — fresh localStorage → 1 card, no dead buttons.
- [ ] **Step 6: Commit** — `refactor(frontend): single labelled demo card, remove dead repo actions`.

### Task 9: Topology panel breathing room + fullscreen (P6)

**Files:**
- Modify: `frontend/src/pages/ReportPage.tsx:454-493` (graphify card)
- Modify: `frontend/src/components/GraphView.tsx` (accept `className`)

- [ ] **Step 1: Implement** — iframe container: `h-[420px] w-full` (was cramped); add fullscreen toggle (`MaterialIcon close_fullscreen/open_fullscreen`) switching to a fixed overlay `inset-8 z-50 h-[calc(100vh-4rem)]` with an Escape handler; title row `truncate`.
- [ ] **Step 2: Verify visually** — screenshot normal + fullscreen; Escape closes.
- [ ] **Step 3: Run frontend tests + commit** — `fix(frontend): topology iframe sizing + fullscreen toggle`.

### Task 10: Final verification & staging pass

- [ ] **Step 1: Full suites** — `$env:LLM_PROVIDER='heuristic'; pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q` exit 0; `cd frontend && npm run build` and `npm test` all green.
- [ ] **Step 2: Rebuild stack** — `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`; all three containers `healthy`.
- [ ] **Step 3: Playwright re-audit** — screenshots of: fresh Repositories (1 card), Metrics (real numbers after ≥2 completed runs), full report page (no `P0 CRITICAL`, wrapped Reason column, real Passed/Failed counts, topology panel), canvas at 1366px (all 7 stages), sidebar collapsed state.
- [ ] **Step 4: Console check** — during one fresh investigation run: zero 4xx console errors.
- [ ] **Step 5: Commit remaining changes** + summary to user.

---

## Appendix A (DEFERRED — user must approve approach): make the failing pytest pass

**Context:** `sample_repo/tests/test_blueprints.py` contains a seeded regression: `test_child_inherits_parent_prefix` expects `/shop/items` but `App.register_blueprint` loses the parent prefix (`/{parent.url_prefix}` never applied to route keys — the deliberate BL-001 defect in `sample_repo/src/tinyroute/app.py:14-24` + `blueprints.py:21-29`). **Verified: the ingest corpus (`database/seeds/`) never references BL-001/blueprints**, so fixing the code does not contradict the seeded RCA narrative. The planned test command (`pytest tests/test_blueprints.py -q`) targets only this file.

**Option A1 — Fix the seeded defect (recommended):** in `App.register_blueprint`, apply `full_path = self.url_prefix + blueprint.url_prefix + rule` to route keys (the code already computes `full_path` but stores `self.routes[full_path]`? — implementer verifies exact lines; expected ~2-line change) and ensure `register_blueprint(parent, child)` merges child routes into the parent under the combined prefix. Result: `test_blueprints.py` green, future investigations report honest `PASSED`, BL-001 stops being a red herring in the demo.

**Option A2 — Keep buggy baseline, change the executed command:** run `pytest tests --deselect` … no; any variant keeps failure — **not viable**.

**Option A3 — Frame-only:** (the already-approved fallback) keep `FAILED` outcome and add a UI explanation chip "Seeded BL-001 baseline regression — expected until the demo fix is applied."

**Recommended: A1** (it makes the demo self-consistent: honest PASSED once the "developer applies the fix"; the report's test evidence then contradicts nothing). Consequence to accept with A1: the demo loses its guaranteed-red test evidence; investigations whose *described* bug is the payment/coupon story still come out `NEEDS_REVIEW`/`INCONCLUSIVE` honestly either way.

**Decision needed from user:** A1 or A3 (A2 dropped). If A1: Task 11 = fix `sample_repo/src/tinyroute/blueprints.py` + `app.py` prefix combination, re-run `pytest sample_repo/tests/test_blueprints.py -q` → 2 passed, add no perf/test harness changes.
