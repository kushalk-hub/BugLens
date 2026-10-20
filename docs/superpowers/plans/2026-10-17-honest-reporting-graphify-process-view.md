# Honest Reporting + Real Graphify + Process View Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (native — the user's chosen
> method this session) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Replace every fabricated report/canvas element with real backend data; render the actual
sample-repo AST graph; rebuild the investigation page as the vertical process view from the approved mock.

**Architecture:** Backend wires the existing tested `code_intelligence.graph.builder.build_repo_graph`
into a new pure renderer `backend/app/services/graphify_render.py` producing a self-contained interactive
HTML artifact (Code Graph + AST Tree tabs) at the unchanged `graphify.html` path, plus a new
`GraphifyMetaResponse` endpoint. Frontend gets pure aggregation/telemetry helpers, honest report labels,
terminal test output, full-width history, and a vertical StageFlow + Node Inspector that consumes only
real fields. Old FlowCanvas removed.

**Tech Stack:** FastAPI + Pydantic v2, stdlib `ast` graph builder (existing), React 18 + Tailwind (light
brutalist system), Vitest, pytest.

**Spec:** `docs/superpowers/specs/2026-10-17-report-canvas-graphify-design.md` (revised per the user's
plan audit — read both; the spec's D1–D5 and acceptance matrix govern).

## Global Constraints

- Never fabricate statuses, measurements, evidence, or operational claims; unavailable → honest label ("—",
  `GRAPH UNAVAILABLE`, `NO TEST RUNS`, "No output captured"). Static UI headings may be hardcoded.
- Enum values come from `shared/enums/status.py` only; error envelope `{error:{code,message,details}}`.
- Backend consumes `code_intelligence` via public functions only (`build_repo_graph`).
- Backend tests hermetic: run with `$env:LLM_PROVIDER='heuristic'`; backend `conftest.py` deletes
  `SAMPLE_REPO_PATH`.
- All artifact output uses **context-specific escaping** — human-readable HTML content goes through
  `html.escape`; the `<script type="application/json">` data block goes through a JSON-safe serializer
  that escapes `<`, `>`, `&`, U+2028/U+2029 as `\uXXXX` so `</script>` can never terminate the block;
  parsed with `JSON.parse`, no eval, no inline JS interpolation.
- graph.json schema: `{schema: "buglens.repo-graph.v1", nodes: [...], edges: [...],
  stats: {files: int, symbols: int, edges: int, invalid_files: int}, truncated: bool,
  dropped_symbols: int, dropped_files: int}` — `stats` is computed **after** edge cleanup and is the
  single source the meta endpoint reads.
- Test-outcome aggregation is deterministic: zero runs → `NO TEST RUNS`; else any FAILED → `FAILED`;
  else any INCONCLUSIVE → `INCONCLUSIVE`; else any NOT_RUN → `NOT RUN`; else `PASSED`.
- Durations (field mapping pinned): investigation-level telemetry uses the status payload's
  `created_at` / `updated_at` (RUNNING → now − created_at, labelled "elapsed"; terminal → updated_at −
  created_at, labelled "duration"); step-level events use each step's own `started_at` / `finished_at`;
  missing any required timestamp → "—" / omitted.
- Provenance label only when `synthetic` present (true → `SYNTHETIC SEED`, false → `LIVE RECORD`);
  missing → no label.
- Timeline events derive only from `steps[]` timestamps; sort key (timestamp, step order); missing →
  omitted; error supersedes finished for a step.

## Review Focus

1. **Legacy investigations** (old runs without timestamps/meta/report.retrieval) — everything renders with
   honest empty states, no crash: pinned by T3 `renders legacy report without retrieval block` + T5 `no
   timestamps timeline` tests.
2. **Mixed test outcomes** — aggregation rule order (FAILED > INCONCLUSIVE > NOT RUN > PASSED): T1
   `aggregateTestOutcome` table test.
3. **Injection via bug title** (user-controlled `title` reaches the artifact) — escaped in HTML: T2
   `artifact_escapes_title_and_repo_text`.
4. **Graph builder failure mid-investigation** — stage SKIPPED + limitation, investigation still
   COMPLETED: T2 extension of backend tests.
5. **Truncation** — repo over 2000 nodes truncates with banner + drop counts reported; truncation is
   deterministic and edge-cleaning: T2 `truncate` + `truncation_is_deterministic` regression tests.

---

### Task 1: Honest aggregation/telemetry helpers (frontend foundation)

**Files:**
- Create: `frontend/src/services/reportAggregation.ts`
- Test: `frontend/src/tests/reportAggregation.test.ts`

**Interfaces (produces, consumed by T3/T5):**
- `aggregateTestOutcome(runs: Array<{outcome: string} | undefined>): 'PASSED'|'FAILED'|'INCONCLUSIVE'|'NOT_RUN'|'NO_TEST_RUNS'` — rule order as in Global Constraints.
- `durationLabel(status: string | undefined, startedAt: string | null | undefined, finishedAt: string | null | undefined, now: () => Date): { value: string; kind: 'elapsed' | 'duration' | 'unknown' }` — RUNNING → now−started ("…s elapsed", kind 'elapsed'); terminal → finished−started when both present (kind 'duration'); any required timestamp missing → kind 'unknown'. **Call mapping:** telemetry passes the investigation payload's `created_at` as `startedAt` and `updated_at` as `finishedAt`; the step timeline uses each step's own `started_at`/`finished_at` and never computes durations itself.
- `buildStepTimeline(steps: Array<{name: string; status: string; started_at: string | null; finished_at: string | null; error: string | null}>): Array<{ at: string; label: string; kind: 'started' | 'finished' | 'error' }>` — per step `started` and (`error` if error, else `finished` when finished); all events sorted by `at` then by input step order; events without `at` omitted.

- [ ] **Step 1: Failing tests** — aggregation table (empty → NO_TEST_RUNS; [FAILED,PASSED] → FAILED; [PASSED,INCONCLUSIVE] → INCONCLUSIVE; [PASSED,NOT_RUN] → NOT_RUN; [PASSED] → PASSED), duration cases (running elapsed; terminal duration; null timestamps → kind 'unknown'), timeline cases (error supersedes finished; equal timestamps keep step order; missing timestamp omitted).
- [ ] **Step 2: RED** — `npm test -- reportAggregation` fails on missing module.
- [ ] **Step 3: Implement** the three pure functions.
- [ ] **Step 4: GREEN** + full `npm test` stays green.
- [ ] **Step 5: Commit** `feat(frontend): deterministic test-outcome aggregation, duration labels, step timeline helpers`.

### Task 2: Real graphify artifact + meta endpoint (backend)

**Files:**
- Create: `backend/app/services/graphify_render.py`
- Modify: `backend/app/services/investigation_service.py:247-267` (`_generate_graph` → uses builder + renderer; same paths/locking/caching)
- Modify: `backend/app/api/v1/investigations.py` (new `GET /investigations/{investigation_id}/graphify/meta`)
- Modify: `backend/app/main.py` (no change — same router) ; Modify: `shared/api_contracts/models.py` (add `GraphifyMetaResponse`); Modify: `docs/api/API_CONTRACTS.md` (section 8c)
- Test: `backend/tests/test_graphify_render.py`, `backend/tests/test_graphify_meta_api.py`
- Fixture: create `tests/fixtures/graph_fixture_repo/` with **exactly 4 files**: `src/pkg/__init__.py`,
  `src/pkg/core.py`, `src/pkg/util.py` (core imports util; classes/functions, a method),
  `tests/test_core.py` — known contents the assertions name.

**Interfaces (produces):**
- `render_graphify_html(graph: RepoGraph, flagged: list[CodeLocation], title: str, extra_events: dict | None = None) -> str` — interactive HTML: header (escaped title, `{files} FILES · {symbols} SYMBOLS · {edges} EDGES`), tab buttons `Code Graph` / `AST Tree` (AST tree toggles a pre-rendered section; button state via hash `#tree` listened on `hashchange`), pan/zoom on the Code Graph SVG, `defines`/`imports` legend, flagged locations outlined + legend line for unmatched flagged locations ("not in graph"). **Escaping is context-specific:** HTML text/attributes via `html.escape`; the JSON data block via `safe_json_script(obj) -> str` which serializes with `<`, `>`, `&`, U+2028/U+2029 escaped as `\uXXXX` (so `</script>` cannot terminate the block).
- `safe_json_script(obj) -> str` — the single serializer used for the data block; unit-tested on its own.
- `truncate_graph(graph: RepoGraph, max_nodes: int = 2000) -> RepoGraph` — **deterministic order first:**
  nodes sorted by `(kind, file_path, start_line, name)` and edges by `(kind, source, target)` before any
  retention decision, so repeated builds of the same repo pick identical survivors. Then drops
  **symbol nodes first**; if file nodes alone would exceed the cap, drops file nodes too; **after
  dropping nodes, removes every edge whose source or target node was dropped** (edges are never
  dangling). Sets `graph.truncated = True` and `graph.dropped_symbols` / `graph.dropped_files` counts
  (renderer shows a banner naming exactly what was dropped).
- `graph_stats(graph: RepoGraph) -> dict` — `{files, symbols, edges, invalid_files}` computed on the
  post-cleanup graph; this exact object is embedded as graph.json `stats`.
- `GraphifyMetaResponse(BaseModel): available: bool; schema_version: str | None = None; files: int = 0; symbols: int = 0; edges: int = 0; invalid_files: int = 0; truncated: bool = False; dropped_symbols: int = 0; dropped_files: int = 0` (shared models) — **generated from the artifact's `graph.json` `stats` object plus its truncation fields** (the endpoint never recounts; one artifact is the single source of truth, so meta can never disagree).
- Endpoint behavior: **unknown investigation id → standard 404 error envelope** (validate via `repository.get` first, like the report endpoint); existing id without artifact → `200 {available: false}`; artifact present → counts from `graph.json` header.

- [ ] **Step 1: Failing render tests** (`test_graphify_render.py`, using the fixture repo through `build_repo_graph(str(fixture_relpath))`): fixture stats exact (`files == 4, symbols > 0, edges include the core→util import`); HTML contains every fixture file path and class/function name (escaped); contains both tab buttons and an `application/json` data block whose `JSON.parse` structure equals the object passed in with `schema == 'buglens.repo-graph.v1'`; **`safe_json_script` unit test**: input containing `</script><img onerror=...>`, `<`, `&`, U+2028 round-trips through `JSON.parse` and the output string contains no raw `</script>`; **title injection test**: title `<script>alert(1)</script>` renders escaped in HTML and, passed through the data block, emits only `\uXXXX` escapes (raw string never appears); **truncation tests**: `truncate_graph` drops symbol nodes first and reports `dropped_symbols`; when even file nodes alone exceed the cap it drops files and reports `dropped_files`; every edge referencing a dropped node is removed (no dangling source/target); **determinism regression test**: build the fixture repo graph and truncate it twice (and truncate two independently built copies at a small cap) → the retained node lists and edge lists are byte-identical; **stats test**: the parsed data block carries `stats == {files, symbols, edges, invalid_files}` equal to `graph_stats(...)` with `edges` counted after cleanup; unmatched flagged location appears in legend text.
- [ ] **Step 2: RED** — pytest fails (module missing).
- [ ] **Step 3: Implement** `graphify_render.py` (layout: files as columns left→right in import order, symbols stacked; pure SVG + inline vanilla JS event wiring reading the JSON block).
- [ ] **Step 4: Failing meta tests** (`test_graphify_meta_api.py`): **unknown investigation id → `404` error envelope**; existing id without artifact → `{available: false}`; after `_generate_graph(investigation_id, [], '<title>', repo_root=fixture)` → meta fields **read from the artifact's `graph.json` `stats` object** (`files`, `symbols`, `edges`, `invalid_files`) plus its `truncated`/`dropped_symbols`/`dropped_files` — assert they equal `graph_stats(...)` and never differ between two calls on the same artifact (`schema_version` == `buglens.repo-graph.v1`). (**Interface change:** `_generate_graph` gains optional `repo_root: str | None = None` parameter defaulting to `SAMPLE_REPO_PATH` so tests can inject the fixture; artifact paths unchanged.)
- [ ] **Step 5: RED** for meta; **Step 6: implement** endpoint + shared model + API_CONTRACTS.md §8c.
- [ ] **Step 7: Wire `_generate_graph`** in investigation_service to builder+renderer; on builder failure keep current SKIPPED+limitation path (extend existing backend workflow test or add: `graph failure keeps investigation COMPLETED with limitation starting 'graphify:'`).
- [ ] **Step 8: GREEN** — `pytest backend/tests -q` exit 0.
- [ ] **Step 9: Commit** `feat(backend): real AST repo graphify artifact + graphify/meta contract endpoint`.

### Task 3: Honest report labels + meta chip (frontend)

**Files:**
- Modify: `frontend/src/services/investigations.ts` (`getGraphifyMeta(id): Promise<GraphifyMetaResponse>`; local `GraphifyMetaResponse` type in `@/types/investigation.ts`)
- Modify: `frontend/src/pages/ReportPage.tsx` (header, topology card header row, history chips)
- Modify: `frontend/src/components/GraphView.tsx` (accept `srcAndHash` switching — simpler: ReportPage appends `#tree` to the same URL; GraphView unaffected except it must not drop the hash on reload; verify/probe unchanged by hash — treat only hash difference as same-src)
- Test: extend `frontend/src/tests/ReportPage.test.tsx`

**Interfaces (consumes):** `aggregateTestOutcome` (T1), `getGraphifyMeta` (T2 endpoint), `report.retrieval?.embedding_backend`, `report.generated_at`, `match.synthetic`.

- [ ] **Step 1: Failing tests** — header shows formatted `generated_at` + aggregation chip (`NO TEST RUNS` when `test_runs: []`); no `SYNTHESIZED`/`STABILIZED` text anywhere; topology chip renders `6 FILES · 12 SYMBOLS · 9 EDGES` from mocked meta, and `GRAPH UNAVAILABLE` when meta `{available:false}`; history chip literally `HYBRID · TF-IDF FALLBACK` from mocked `report.retrieval.embedding_backend`, chip absent when `retrieval` null; match with `synthetic: true` → `SYNTHETIC SEED`, `false` → `LIVE RECORD`, missing field → no provenance chip; `AST Tree View` button enabled and clicking appends `#tree` to iframe src (Code Graph tab back to `#code`).
- [ ] **Step 2: RED**; **Step 3: implement** header/topology/history changes + tab buttons (AST Tree View becomes a real button; remove "unavailable" styling); meta is fetched once when the report loads — report pages are only visible at terminal time, one fetch cannot go stale; **Step 4: GREEN** (`npm test`, grep no `SYNTHESIZED|EMBEDDING VECTORS|AST CLUSTER` in ReportPage); **Step 5: Commit** `feat(frontend): honest report labels, live graphify meta chip, real AST Tree tab`.

### Task 4: Report layout + test-run terminal

**Files:**
- Modify: `frontend/src/pages/ReportPage.tsx` (grid rework + `TestRunItem` terminal rework)
- Test: extend `frontend/src/tests/ReportPage.test.tsx`

- [ ] **Step 1: Failing tests** — DOM structure assertions: Historical Evidence section rendered **after** the two-column block with `lg:col-span-2` (full width); Test Runs card sits in the right column; terminal: FAILED run auto-expanded showing `$ pytest tests/test_blueprints.py -q`, `exit:2`, distinct `stdout:` / `stderr:` text blocks; PASSED run collapsed behind a toggle; >400-line stdout truncated with "…N lines truncated"; both outputs absent → "No output captured for this run."; rendered output rendered as text (assert no HTML injection when stdout contains `<b>`).
- [ ] **Step 2: RED**; **Step 3: implement** grid (`grid-cols-1 lg:grid-cols-2`, history `lg:col-span-2`) + terminal panel (mono dark block, `whitespace-pre-wrap`, capped slice + note); **Step 4: GREEN** + build; **Step 5: Commit** `feat(frontend): full-width historical evidence, test-run terminal panel`.

### Task 5: Investigation process view (Image-4 rework)

**Files:**
- Create: `frontend/src/components/process/StageProcessView.tsx` (center column: 7 vertical stage cards + connectors + indeterminate bar on ACTIVE card; clicking a card selects it)
- Create: `frontend/src/components/process/StageInspector.tsx` (right column: Node Inspector, Execution Telemetry with `durationLabel`, EVIDENCE = hypotheses+locations+runs+matches (each summand shown), STEP TIMELINE with `buildStepTimeline`)
- Modify: `frontend/src/services/stageMapping.ts` (extend `StageContext` with `historyCount/historyTop`, `locations`, `graphifyMeta`) — keep existing regex mapping + `extras` listed verbatim in inspector
- Modify: `frontend/src/pages/InvestigationPage.tsx` (replace FlowCanvas block with the two new components; delete zoom/minimap UI)
- Delete: `frontend/src/components/canvas/FlowCanvas.tsx`, `frontend/src/tests/flowCanvas.test.tsx`, and the FlowCanvas cases in `light-canvas.test.tsx` (verify via grep that nothing else imports FlowCanvas first; if the list page uses it, that page keeps the new process components instead)
- Test: create `frontend/src/tests/StageProcessView.test.tsx`, extend `stageMapping` tests if they exist

**Interfaces (consumes):** `StageState[]` + `extras` (existing `mapStepsToStages`), T1 helpers, report data already fetched by the page.

- [ ] **Step 1: Failing tests** — renders 7 cards ordered submit→report; ACTIVE card contains an indeterminate progress element (`aria-busy`, no numeric %); error step card shows its `error` text; inspector shows telemetry with `durationLabel` output and evidence summands; timeline renders only `buildStepTimeline` events (missing timestamps → section shows "No timestamped events yet"); inspector empty states visible when counts are 0; **graph meta refresh rule**: while RUNNING with `meta.available === false`, the Graph inspector section shows "Generating…"; when the investigation status transitions to terminal, meta is re-fetched (effect keyed on the status change, same trigger as the report fetch) so the section can never stay stale after generation completes; no `FlowCanvas` import left (`grep -r FlowCanvas frontend/src` → 0).
- [ ] **Step 2: RED**; **Step 3: implement** the components + page rewiring + deletions; **Step 4: GREEN** (`npm test`, `npm run build`); **Step 5: Verify visually** in staging at 1366px (running + completed investigation; screenshots archived); **Step 6: Commit** `feat(frontend): vertical investigation process view with node inspector, live telemetry, step timeline`.

### Task 6: Final verification & staging pass

- [ ] **Step 1:** `$env:LLM_PROVIDER='heuristic'; pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q` exit 0; `cd frontend && npm test` && `npm run build` green.
- [ ] **Step 2:** `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`; all healthy; `/api/v1/health`, `/api/v1/metrics` OK.
- [ ] **Step 3:** Playwright matrix over a NEW investigation: report (header real, chips, terminal, full-width history, **both graph tabs + no raw `</script>` in the iframe document**, flagged-highlight visible via screenshot, fullscreen), canvas page (inspector/telemetry/timeline incl. the meta-refresh-on-terminal rule; running + completed states), legacy old investigation renders; `/graphify/meta` returns 404 envelope for a bogus id and `{available:false}` for a graph-less existing id, and its counts are read from the artifact's `stats` object (spot-check equals the artifact header); console error-free; 1366px screenshots archived; `API_CONTRACTS.md` reflects the exact `GraphifyMetaResponse` shape incl. truncation fields.
- [ ] **Step 4:** Commit stragglers + summary to user.
