# Real LLM Reasoning, Real Graphify, Live Canvas, Postgres Docker — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the demo show reasoning that really came from OpenRouter, a graph really produced by Graphify-Labs, a pipeline canvas that names what actually ran, and a Docker stack that really uses Postgres.

**Architecture:** Five independent seams, each fixed behind its existing interface: (1) plan provenance is captured and persisted instead of silently discarded, (2) the LLM failure path becomes visible rather than presented as analysis, (3) `code_intelligence/graph/graphify_adapter.py` is repaired to drive the real `graphify` CLI and the backend prefers its artifacts, (4) the backend owns the seven real lifecycle stages and writes a real summary per stage, (5) compose passes the settings that its own Dockerfiles assume.

**Tech Stack:** Python 3.12 / FastAPI / pydantic-settings / pytest; React 18 + TypeScript + Vite + Vitest; PostgreSQL 16 + pgvector; `graphifyy` 0.9.92 (Graphify-Labs CLI); Docker Compose.

**Spec:** No separate design doc — the user opted to skip the design conversation, so the requirements are captured verbatim in **Requirements** below and this plan is the contract.

---

## Requirements (verbatim from the request)

1. "improve investigation node it doesnt give us clear idea of the process and it is synthetic" — the pipeline must show what actually ran, per stage.
2. "i wanted the llm should reason and generate report properly" — OpenRouter reasoning must land in the report; heuristic templates must never be presented as reasoning.
3. "add the real graphify visualisation of sample_repo … `code_intelligence/graph/graphify_adapter.py` can do the real https://github.com/Graphify-Labs/graphify adapter" producing `graph.html`, `GRAPH_REPORT.md`, `graph.json`, and "take graphify.html and replace that ugly looking exciting diagram of Interactive Code Topology".
4. "in root cause hypothesis we can see the repetition of heuristic response … we need to check and config it so it will use real LLM response".
5. "layout changes and the width of Flagged Source Locations, Verified Facts (15), Remaining Unknowns (2) to get match with width of the report".
6. "recreate the docker build … i want that our system should use the real postgres db not the memory db mode", with new bug tickets against `D:\BugLens\sample_repo`.

## Evidence gathered before planning (facts, not assumptions)

| Finding | Evidence |
|---|---|
| The LLM path works and reasons well | Live probe from the repo venv: `openrouter/free` → `nvidia/nemotron-3.5-super-vl:free`, HTTP 200, **23.9 s**, 508/1447 tokens, `source=llm`, a genuine hypothesis about `apply_coupon` ordering. |
| Real Graphify works on the sample repo and is fast | `graphify extract sample_repo --code-only --no-cluster --out <tmp>` → **3.2 s**, 118 nodes / 184 edges, no API key. `cluster-only --no-label` → **0.9 s** (writes `GRAPH_REPORT.md` + `graph.html` + `graph.json`). `export html` → **0.6 s**, 113 KB self-contained page. |
| `graphify_adapter.py` was **not** broken at its 3rd step (corrected during Task 3) | `export html` does accept a positional directory on 0.9.91, so the original three-step sequence completed in 6.4 s. The real defects were: nothing called the adapter; `cluster-only` without `--no-label` can call an LLM when a backend key is present; and `graphify_meta` read a `stats`/`edges` shape that Graphify's `graph.json` does not have (it uses `nodes`/`links`), so counts would have read 0. See the Task 3 correction block. |
| The Docker backend never installs Graphify | `docker/backend.Dockerfile` installs fastapi, uvicorn, pydantic, pydantic-settings, httpx, psycopg, pgvector, pytest only. |
| Dev Docker silently uses the in-memory store | `docker-compose.yml` sets `DATABASE_URL` to Postgres but never sets `INVESTIGATION_REPOSITORY`, and `.dockerignore` excludes `.env` — so `Settings.investigation_repository` falls back to `"memory"`. Only `docker-compose.prod.yml` sets it to `postgres`. |
| LLM telemetry is lost in Postgres | `investigation_plans` has no `llm_calls` column; `save_plan`/`get_plan` do not carry it. `ReportPage.tsx:660` already renders `report.llm_calls`. |
| The canvas stage names are wrong, not just empty | `run_investigation_background` writes execution progress into the *planner's* steps by index. Index 0 is named "Reproduce the reported behavior using the provided steps" but performs **retrieval**; index 3 is named "Compare supplied historical matches" but performs **test execution**. That is why the timeline reads plausibly but describes the wrong work. |
| `d:\BugLens\.env` | `LLM_PROVIDER=openrouter`, `OPENROUTER_MODEL=openrouter/free`, `OPENROUTER_API_KEY` set, `DATABASE_URL=sqlite:///./buglens_demo.db`, `INVESTIGATION_REPOSITORY=memory`, `SAMPLE_REPO_PATH=D:/BugLens/sample_repo/`. |

## Global Constraints

- `AGENTS.md` module boundaries hold: `ai/` never touches HTTP or subprocesses; `code_intelligence/` owns parsing and subprocess execution; `backend/` coordinates; `retrieval/` owns embeddings and search.
- Any change to `shared/api_contracts/` or `database/schema.sql` also updates `docs/api/API_CONTRACTS.md` / `docs/database/DATABASE_DESIGN.md` in the same commit.
- New table/column ⇒ `database/schema.sql` **and** a numbered idempotent migration in `database/migrations/`.
- New status/constant ⇒ `shared/enums/status.py` first.
- `null` means "not yet available"; empty collections are `[]`, never `null`.
- Never fabricate results. Absence of evidence is reported as absence, with the reason.
- Every new or changed public function has a unit test; every bug fix has a regression test.
- Do not store secrets or tokens in the database.
- Backend tests stay hermetic (in-memory repository, no retrieval I/O, no `SAMPLE_REPO_PATH`).
- Frontend: `npx vitest run` and `npm run build` must stay clean; no dead buttons (disabled-with-tooltip or working, never a dead click).
- `graphify` must run with `--code-only` and without `--global`; it must never write into `sample_repo`.

## Review Focus

Input classes and failure modes the requirements imply but no single task's tests fully cover. Each has a test in the task that owns the code.

1. **The LLM returns 200 but its content is not valid JSON** for `InvestigationPlan` (free routers may route to a model that wraps JSON in prose). A user expects the report to say the model's output was unusable, not to silently show template text.
2. **The LLM call takes longer than the in-process watchdog**, so a run that is genuinely still reasoning gets marked FAILED. A user expects a slow-but-working run to finish.
3. **`graphify` is absent or the sample repo is not mounted**, so generation fails. A user expects the report to state the reason and still return every other section.
4. **The graph HTML is opened without network access**, so its CDN script cannot load. A user expects to be told the page needs the CDN, not to see a blank black box.
5. **An investigation created before this change is reopened** (steps without `key`/`summary`, plan without `llm_calls`). A user expects old records to still render rather than crash.

---

### Task 1: Plan provenance survives the database (contract + schema + repository)

The report already renders `llm_calls`; Postgres throws it away. Until this lands, "use the real LLM response" cannot be verified in the Postgres stack the demo will run.

**Files:**
- Create: `database/migrations/0005_investigation_plan_llm_calls.sql`
- Modify: `database/schema.sql` (the `investigation_plans` block)
- Modify: `backend/app/repositories/investigation_repository.py` (`PostgresInvestigationRepository.save_plan`, `.get_plan`)
- Modify: `docs/database/DATABASE_DESIGN.md`
- Test: `database/tests/test_schema.py`, `backend/tests/test_investigation_plan_persistence.py` (create)

**Interfaces:**
- Consumes: `shared.api_contracts.models.InvestigationPlan` (already has `llm_calls: list[LLMCallTelemetry]`), `LLMCallTelemetry`.
- Produces: column `investigation_plans.llm_calls jsonb NOT NULL DEFAULT '[]'`; `get_plan()` returns `InvestigationPlan.llm_calls` populated; nothing else changes signature.

- [ ] **Step 1: Write the failing schema test**

In `database/tests/test_schema.py`, add:

```python
def test_investigation_plans_persists_llm_calls():
    block = re.search(r"CREATE TABLE IF NOT EXISTS investigation_plans\b.*?\);", SCHEMA, re.DOTALL)
    assert block, "investigation_plans table not found"
    assert re.search(r"llm_calls\s+jsonb", block.group(0)), "llm_calls column missing"


def test_every_schema_column_change_has_a_migration():
    """schema.sql and migrations/ must not drift: every migration file is numbered and non-empty."""
    migrations = sorted((Path(__file__).resolve().parents[1] / "migrations").glob("[0-9][0-9][0-9][0-9]_*.sql"))
    assert migrations, "no migrations found"
    numbers = [int(p.name[:4]) for p in migrations]
    assert numbers == sorted(set(numbers)), f"duplicate migration number in {numbers}"
    assert (Path(__file__).resolve().parents[1] / "migrations" / "0005_investigation_plan_llm_calls.sql") in migrations
```

- [ ] **Step 2: Run it to confirm it fails**

Run: `pytest database/tests/test_schema.py -q`
Expected: FAIL — `llm_calls column missing` and the `0005` assertion.

- [ ] **Step 3: Add the column to `schema.sql` and create migration `0005`**

In `database/schema.sql`, inside `CREATE TABLE IF NOT EXISTS investigation_plans`, after `retrieval jsonb,`:

```sql
    llm_calls        jsonb NOT NULL DEFAULT '[]',
```

`database/migrations/0005_investigation_plan_llm_calls.sql` must be idempotent in the same style as `0004`:

```sql
ALTER TABLE investigation_plans
    ADD COLUMN IF NOT EXISTS llm_calls jsonb NOT NULL DEFAULT '[]';
```

- [ ] **Step 4: Persist and read it in the Postgres repository**

`save_plan` — add `llm_calls` to the column list, the `VALUES` list (`%s::jsonb`), and the `DO UPDATE SET` list, binding `json.dumps([c.model_dump(mode="json") for c in plan.llm_calls])`.
`get_plan` — select `llm_calls` alongside `source` and pass `llm_calls=row[5]` into `InvestigationPlan(...)`.

- [ ] **Step 5: Write the round-trip regression test**

`backend/tests/test_investigation_plan_persistence.py` — assert both repositories round-trip provenance, using only the in-memory one (the Postgres path is covered by Step 1's schema assertions plus the Step 7 smoke run):

```python
def test_in_memory_repository_round_trips_llm_calls():
    repo = InMemoryInvestigationRepository()
    plan = InvestigationPlan(
        source="llm",
        llm_calls=[LLMCallTelemetry(provider="openrouter", model="m", latency_ms=1234.0,
                                    prompt_tokens=508, completion_tokens=1447, succeeded=True)],
    )
    repo.save_plan("11111111-1111-1111-1111-111111111111", plan)
    loaded = repo.get_plan("11111111-1111-1111-1111-111111111111")
    assert loaded.source == "llm"
    assert loaded.llm_calls[0].model == "m"
```

- [ ] **Step 6: Update the docs**

`docs/database/DATABASE_DESIGN.md`: add `llm_calls` to the `investigation_plans` column table with the note "one entry per LLM invocation, success or failure; `succeeded=false` carries the reason the deterministic plan was used instead".

- [ ] **Step 7: Run the tests and commit**

Run: `pytest database/tests backend/tests/test_investigation_plan_persistence.py -q`
Expected: PASS.

```bash
git add database/schema.sql database/migrations/0005_investigation_plan_llm_calls.sql \
        database/tests/test_schema.py backend/app/repositories/investigation_repository.py \
        backend/tests/test_investigation_plan_persistence.py docs/database/DATABASE_DESIGN.md
git commit -m "feat(database): persist plan llm_calls provenance so the report can show real model usage"
```

---

### Task 2: The LLM fallback becomes visible, with its reason

Silent fallback is the reason a heuristic template can pass for reasoning. This task keeps the deterministic fallback (it must never fail a run) but attaches the failure as telemetry and marks the plan `source="heuristic"`.

**Files:**
- Modify: `ai/llm/client.py` (`plan_with_llm` → add `plan_with_llm_detailed`, keep `plan_with_llm` as a thin wrapper)
- Modify: `ai/llm/fallback.py` (add `get_fallback_planner`)
- Modify: `ai/llm/providers.py` (`get_provider` unchanged; used as-is)
- Test: `ai/tests/test_llm_client.py`

**Interfaces:**
- Consumes: `plan_with_llm(bug, history_matches, code_locations, *, provider) -> InvestigationPlan | None` (existing signature, preserved).
- Produces:
  - `plan_with_llm_detailed(bug, history_matches, code_locations, *, provider) -> tuple[InvestigationPlan | None, LLMCallTelemetry]` — never raises; the telemetry is always populated (`succeeded=True` with model/latency/tokens, or `succeeded=False` with `error` naming the failure class).
  - `get_fallback_planner(settings=None) -> Planner` — returns a planner that yields an LLM plan when the call succeeds and otherwise `heuristic_plan(...)` carrying `source="heuristic"` plus the failed `LLMCallTelemetry` in `llm_calls`; returns `heuristic_plan`-only planner when no provider is configured.

- [ ] **Step 1: Write the failing tests**

`ai/tests/test_llm_client.py` — add:

```python
def test_detailed_planner_reports_success_telemetry():
    provider = _StubProvider('{"facts": [], "hypotheses": [], "steps": [], "unknowns": []}',
                             model="stub-model", latency_ms=42.0)
    plan, call = plan_with_llm_detailed(_bug(), [], [], provider=provider)
    assert plan is not None and plan.source == "llm"
    assert call.succeeded is True and call.model == "stub-model" and call.latency_ms == 42.0


def test_detailed_planner_reports_reason_when_output_is_unusable():
    provider = _StubProvider("I am afraid I cannot do that.", model="stub-model", latency_ms=7.0)
    plan, call = plan_with_llm_detailed(_bug(), [], [], provider=provider)
    assert plan is None
    assert call.succeeded is False
    assert call.model == "stub-model"
    assert "JSON" in (call.error or "")          # names the failure, never empty


def test_fallback_planner_marks_heuristic_and_keeps_the_reason():
    provider = _StubProvider("not json", model="stub-model", latency_ms=7.0)
    planner = get_fallback_planner(_settings(provider))
    plan = planner(_bug(), [], [])
    assert plan.source == "heuristic"
    assert plan.llm_calls and plan.llm_calls[0].succeeded is False


def test_fallback_planner_returns_llm_plan_when_it_works():
    provider = _StubProvider('{"facts": ["f"], "hypotheses": [{"statement": "s"}], "steps": [], "unknowns": []}',
                             model="stub-model", latency_ms=9.0)
    planner = get_fallback_planner(_settings(provider))
    plan = planner(_bug(), [], [])
    assert plan.source == "llm"
    assert plan.llm_calls[0].succeeded is True
```

Reuse the module's existing stub-provider pattern; if `_StubProvider` does not exist, add it as a local `LLMProvider` subclass returning `LLMResult(text, provider="stub", model=..., latency_ms=...)`.

- [ ] **Step 2: Run them to confirm they fail**

Run: `pytest ai/tests/test_llm_client.py -q`
Expected: FAIL — `plan_with_llm_detailed` / `get_fallback_planner` are not defined.

- [ ] **Step 3: Implement `plan_with_llm_detailed`**

In `ai/llm/client.py`, extract the body of `plan_with_llm` into `plan_with_llm_detailed`; on the `BugLensError` / `ValueError` / `TypeError` paths return `(None, LLMCallTelemetry(provider=provider.name, model=getattr(provider, "model", "unknown"), latency_ms=<measured>, succeeded=False, error=f"{type(exc).__name__}: {exc}"[:300]))`. Time the call with `time.perf_counter()` so failures carry a latency too. `plan_with_llm` becomes `return plan_with_llm_detailed(...)[0]`.

- [ ] **Step 4: Implement `get_fallback_planner`**

In `ai/llm/fallback.py` (which already imports `heuristic_plan` lazily to avoid a cycle):

```python
def get_fallback_planner(settings: Any = None):
    """Planner that prefers the LLM and records why the deterministic plan was used."""
    from ai.llm.client import plan_with_llm_detailed
    from ai.llm.providers import get_provider
    from ai.workflows.investigation_graph import heuristic_plan

    provider = get_provider(settings)
    if provider is None:
        return None

    def _planner(bug, history_matches, code_locations):
        plan, call = plan_with_llm_detailed(bug, history_matches, code_locations, provider=provider)
        if plan is not None:
            return plan
        fallback = heuristic_plan(bug, history_matches, code_locations)
        fallback.llm_calls = [call]
        return fallback

    return _planner
```

Returning `None` when there is no provider keeps `run_investigation`'s existing "no planner ⇒ heuristic" path, and therefore keeps existing tests green.

- [ ] **Step 5: Point the backend at it**

In `backend/app/services/investigation_service.py`, change `planner = llm_client.get_planner(get_settings())` to `planner = get_fallback_planner(get_settings())` (import from `ai.llm.fallback`), and drop the now-unused `llm_client` import if nothing else uses it.

- [ ] **Step 6: Run the AI and backend tests and commit**

Run: `pytest ai/tests backend/tests -q`
Expected: PASS.

```bash
git add ai/llm/client.py ai/llm/fallback.py ai/tests/test_llm_client.py backend/app/services/investigation_service.py
git commit -m "feat(ai): record why the deterministic plan was used instead of hiding it"
```

---

### Task 3: Real Graphify artifacts, preferred over the home-grown renderer

> **CORRECTION (checked against the installed `graphifyy` 0.9.91, not assumed).** The
> pre-flight claim in §Evidence that "`graphify_adapter.py` is broken at its 3rd step"
> is **wrong for this version**: `export html` accepts a positional directory, so the
> original three-step adapter ran end to end (6.4 s on `sample_repo`, 112 KB page). The
> real defects were different and are what this task actually fixes:
>
> 1. **Nothing called the adapter.** `export_graphify_artifacts` had no production
>    caller; `_generate_graph` always used the built-in renderer. The user's "ugly
>    diagram" is that renderer, and no amount of adapter quality would have changed it.
> 2. **`cluster-only` without `--no-label` can spend quota.** It calls
>    `generate_community_labels`, which consults `GEMINI_API_KEY`, `OPENAI_API_KEY`,
>    `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `MOONSHOT_API_KEY`, `OLLAMA_API_KEY`.
>    With none set it falls back to deterministic hub labels (0 tokens, as observed);
>    with one set it makes real LLM calls. `--no-label` makes the pipeline offline and
>    deterministic, which is what a demo needs.
> 3. **A third step is unnecessary.** `cluster-only` already regenerates `graph.html`
>    (111.7 KB, byte-comparable to the `export html` page), so the sequence is two
>    commands, not three.
> 4. **Counts would have read zero.** Graphify's `graph.json` has no `stats` object and
>    calls its edges **`links`**; `graphify_meta` read `stats["edges"]`, so the report
>    chip would have shown `0 FILES · 0 SYMBOLS · 0 EDGES`.

**Files:**
- Modify: `code_intelligence/graph/graphify_adapter.py`
- Modify: `backend/app/services/investigation_service.py` (`_generate_graph`, `graphify_meta`)
- Modify: `shared/api_contracts/models.py` (`GraphifyMetaResponse.origin`), `docs/api/API_CONTRACTS.md` §8c
- Test: `code_intelligence/tests/test_graphify_adapter.py` (rewritten), `backend/tests/test_graphify_meta_api.py` (extended)

**Interfaces:**
- Consumes: `export_graphify_artifacts(repo_path: str | Path, output_dir: str | Path = "graphify-out") -> GraphifyResult` — public signature and field names preserved (`html_path`, `report_path`, `json_path`, `error`, `raw_output`).
- Produces: on success `GraphifyResult(success=True, html_path=…/graph.html, report_path=…/GRAPH_REPORT.md, json_path=…/graph.json)`; on any failure `success=False` with a human-readable `error` and no exception escaping.
- Adds: `GraphifyMetaResponse.origin` (`graphify-labs` | `buglens` | `unknown`) so the report can state which renderer produced the page.

- [x] **Step 1: Write the failing adapter tests** — CLI-contract test (monkeypatched argv), timeout, non-zero exit, missing-artifact, missing-CLI, plus real-CLI tests for artifact production and "never writes into the repository".
- [x] **Step 2: Run them to confirm the failure** — the two CLI-contract tests failed; the real-CLI tests **passed**, which is what exposed the wrong premise above.
- [x] **Step 3: Repair the adapter** — two-step sequence, both verified:

  1. `graphify extract <repo> --code-only --no-cluster --out <output_dir>` (timeout 300 s) — writes `<output_dir>/graphify-out/graph.json`.
  2. `graphify cluster-only <output_dir> --no-label` (timeout 180 s) — writes `GRAPH_REPORT.md`, `graph.json` (clustered) and `graph.html` into `<output_dir>/graphify-out/`.

  `--no-label` keeps the pipeline offline (community labels stay `Community N`). Never pass `--global`, and never pass the repository path to a command that writes. Failure contract kept: non-zero exit, timeout, missing CLI and missing artifacts all return `success=False` with `error` text.

- [x] **Step 4: Run the adapter tests** — 10 passed (2 real-CLI runs).
- [x] **Step 5: Prefer the real artifact in `_generate_graph`** — real Graphify first via the `_export_real_graphify` seam; on failure fall back to the built-in renderer and write `graphify-source.json` (`{"origin", "note"}`). The reason reaches the report as `graphify: Graphify-Labs could not render this repository (<reason>); the built-in renderer was used instead.`
- [x] **Step 6: Cover both branches** — `test_real_graphify_page_is_served_and_counted` (origin `graphify-labs`, `vis-network` in the served page, counts equal the artifact's `nodes`/`links`, nothing written into the fixture repo) and `test_fallback_renderer_is_declared_in_the_report` (origin `buglens`, limitation names the adapter's reason).
- [x] **Step 7: Run the tests and commit** — full suite green.

While here: the report previously **dropped** every limitation persisted during the run (`save_limitations` was write-only, so a graph failure the run had recorded never reached the reader). `_get_investigation_report_impl` now merges persisted limitations.

---

### Task 4: The canvas names the work that actually ran

**Files:**
- Modify: `shared/api_contracts/models.py` (`InvestigationStep`: add `key`, `summary`)
- Modify: `backend/app/services/investigation_service.py` (stage seeding, `_set_stage`, per-stage summaries)
- Modify: `frontend/src/services/stageMapping.ts`
- Modify: `frontend/src/types/investigation.ts`
- Modify: `docs/api/API_CONTRACTS.md`
- Test: `backend/tests/test_investigations.py` (extend), `frontend/src/tests/stageMapping.test.ts`

**Interfaces:**
- Consumes: `StepStatus`, `InvestigationStep`.
- Produces:
  - `InvestigationStep.key: str | None = None` and `InvestigationStep.summary: str | None = None`.
  - `STAGE_KEYS = ("submit", "retrieve", "localize", "plan", "graph", "tests", "report")` in `backend/app/services/investigation_service.py`, with `LIFECYCLE_STAGE_NAMES` mapping each key to the label the canvas already uses ("Submit Bug", "Retrieve History", "Localize Code", "Plan Hypotheses", "Code Graph", "Run Tests", "Evidence Report").
  - `mapStepsToStages` binds by `step.key` when present, and falls back to today's regex mapping when `key` is absent (old records stay renderable).

> **Deviation:** `STAGE_KEYS` orders `plan` before `graph`. The planner runs
> before the graph is generated, so this is the order the stages actually happen in;
> the canvas lights up left-to-right instead of jumping. The frontend stage array
> was reordered to match.

- [x] **Step 1: Write the failing backend test**

Two tests in `backend/tests/test_investigations.py`: `test_steps_carry_the_real_lifecycle_keys_and_summaries`
(every stage keyed, labelled, and summarised) and `test_stage_updates_follow_the_key_not_the_position`
(a planner returning two unrelated steps must not shift execution onto them).

- [x] **Step 2: Run it to confirm it fails**

Both failed. The second one printed the planner's own step names as the canvas
content — the defect in one line.

- [x] **Step 3: Add the fields to the contract and seed the real stages**

- `InvestigationStep`: added `key: str | None = None`, `summary: str | None = None`.
- `create_investigation` seeds `_seed_lifecycle_steps(created_at)`: seven steps with
  `key`, the canvas label as `name`, `summary=None`, and `submit` already DONE with
  real timestamps and "Created via POST /investigations (201).". The offline
  template's facts/unknowns are kept by seeding `heuristic_plan(request)` and then
  replacing only its `steps`, so the background run still has something to replace.
- `run_investigation_background` addresses stages by key (`_set_stage(..., key, ...)` →
  `STAGE_KEYS.index(key)`); position arithmetic is gone.
- Summaries are filled from values already in hand by `_retrieve_summary`,
  `_localize_summary`, `_graph_summary`, `_plan_summary`, `_tests_summary`,
  `_report_summary`.

- [x] **Step 4: Write the failing frontend test**

Three tests in `frontend/src/tests/stageMapping.test.ts`: key-bound stages show
their summaries, a keyed `graph` step beats the context fallback, and a keyless step
stays visible in `extras`.

- [x] **Step 5: Run it, implement the mapping, re-run**

`mapStepsToStages` now indexes keyed steps first (`keyed` map + `stageFromStep`,
which prefers `summary`, then `error`, then the context value) and falls back to the
name regexes only for steps with no key. 8 tests pass; the 5 pre-existing ones are
unchanged. Contract change: `key`/`summary` documented in `API_CONTRACTS.md` §4.

- [x] **Step 6: Show the summary in the canvas and inspector**

`StageProcessView.tsx` already renders `stage.detail`, which is now the stage's own
summary. `InvestigationPage.tsx`'s `StageInspector` prefers `stage.detail` over its
previous report-derived counts, so a node reads "source=llm · nvidia/nemotron-3:free ·
2.4s" rather than "1 hypotheses in report.".

- [x] **Step 7: Update `docs/api/API_CONTRACTS.md`, run everything, commit**

`pytest` → **207 passed, 5 skipped**. Frontend `vitest` → **72 passed**; `npm run build` clean.

```bash
git add shared/api_contracts/models.py backend/app/services/investigation_service.py backend/tests/test_investigations.py \
        frontend/src/services/stageMapping.ts frontend/src/types/investigation.ts frontend/src/tests/stageMapping.test.ts \
        frontend/src/pages/InvestigationPage.tsx docs/api/API_CONTRACTS.md
git commit -m "feat(backend,frontend): pipeline canvas reports the stage that really ran, with its evidence"
```

---

### Task 5: The report shows where its hypotheses came from

**Files:**
- Modify: `frontend/src/services/reportAggregation.ts` (`describeReasoningSource` added
  alongside the existing `aggregateTestOutcome` / `durationLabel` / `buildStepTimeline`)
- Modify: `frontend/src/pages/ReportPage.tsx` (hypotheses card header + notice, graphify card, Graphify report panel)
- Modify: `frontend/src/components/GraphView.tsx` (light tokens, taller frame, caveat)
- Modify: `backend/app/api/v1/investigations.py` + `backend/app/services/investigation_service.py` (new §8d route)
- Test: `frontend/src/tests/reportAggregation.test.ts` (new), `ReportPage.test.tsx`, `GraphView.test.tsx`, `backend/tests/test_graphify_meta_api.py`

**Interfaces:**
- Consumes: `report.llm_calls: LLMCallTelemetry[]` (already typed), `report.hypotheses`, `getGraphifyUrl(id)`, `getGraphifyMeta(id)`, and a new `getGraphifyReport(id): Promise<string>`.
- Produces: `describeReasoningSource(llmCalls: LLMCallTelemetry[]): { label, tone: 'llm' | 'heuristic', detail }` in `frontend/src/services/reportAggregation.ts`, exported for testing. Labels: `REASONED BY <model>` for a successful plan; `DETERMINISTIC TEMPLATE — NO LLM PLAN` otherwise, with `detail` carrying the reason (or "No LLM call was recorded…" when there is no telemetry at all).

- [x] **Step 1: Write the failing helper test** — 4 tests in a new `reportAggregation.test.ts` (model named + latency formatted; template label + reason; no-telemetry case; rate limit named distinctly). RED: the module had no such export.
- [x] **Step 2: Run it to confirm it fails** — 4 failed as expected.
- [x] **Step 3: Implement the helper and render it on the hypotheses card**
  - Helper added. `tone` distinguishes a real model plan from the template; `detail` carries provider/model/latency/tokens, or the failure reason. `RATE_LIMITED` and `UPSTREAM_ERROR` are named as distinct causes.
  - `ReportPage.tsx`: the `{n} CANDIDATES PROBED` chip now sits next to a provenance label (green `REASONED BY <model>` / amber `DETERMINISTIC TEMPLATE — NO LLM PLAN`), with `detail` underneath and, when the template was used, a bordered notice: "These statements are the deterministic investigation template, not model output."
  - Graphify card: the fake `Code Graph (Active)` / `AST Tree View` tabs are gone (the shipped `graph.html` has its own controls). Replaced with **Open in new tab** and **Fullscreen**. The subtitle now states which renderer drew the page and that the Graphify page loads its layout engine from `unpkg.com`.
  - New **Graphify Report** panel: fetches `GET …/graphify/report` and shows Graphify's `GRAPH_REPORT.md` as plain text in a `<pre>`, with three explicit states (loading / empty / present) and an honest note when none exists.
- [x] **Step 4: Restyle `GraphView` and raise the frame height**
  - Stale dark-theme tokens (`border-border`, `bg-bg-base`, `text-text-muted`, amber-950, `bauhaus/BrutalButton`) replaced with the light tokens used across the report. Frame 480 → 560 px. `sandbox="allow-scripts"` kept, with a comment on why that is the right least-privilege value. The unpkg.com caveat renders under the frame.
- [x] **Step 5: New backend route for the highlights** — `GET /api/v1/investigations/{id}/graphify/report` returns `text/markdown` (FastAPI's `TextResponse` is not re-exported; `PlainTextResponse` is). 404 with a message that says *why* there is no report, so the frontend can distinguish "none exists" from "not fetched yet". Documented as §8d in `API_CONTRACTS.md`.
- [x] **Step 6: Run the frontend tests and build** — `vitest` green (the 4 touched files: 24 tests); `npm run build` clean. `pytest backend/tests/test_graphify_meta_api.py -q` → 7 passed.

> **Process note (worth remembering):** `reportAggregation.ts` already existed with
> `aggregateTestOutcome`, `durationLabel` and `buildStepTimeline`. The first draft of
> Step 3 wrote over it and deleted those exports; `npm run build` caught it
> immediately (`ReportPage.tsx` imports `aggregateTestOutcome`). The file was restored
> from `HEAD` and the new helper appended. A new file would have been the safer first
> move — prefer extending an existing module over replacing it, and let `tsc` be the
> check.

```bash
git add frontend/src/services/reportAggregation.ts frontend/src/pages/ReportPage.tsx frontend/src/components/GraphView.tsx \
        frontend/src/tests/reportAggregation.test.ts frontend/src/tests/ReportPage.test.tsx frontend/src/tests/GraphView.test.tsx \
        backend/app/api/v1/investigations.py backend/app/services/investigation_service.py backend/tests/test_graphify_meta_api.py \
        docs/api/API_CONTRACTS.md
git commit -m "feat(frontend): report names its reasoning source and embeds the real graphify page"
```

---

### Task 6: Report layout matches the report width

**Files:**
- Modify: `frontend/src/pages/ReportPage.tsx`
- Test: `frontend/src/tests/ReportPage.test.tsx`

**Interfaces:** No new interfaces; DOM structure and classes only.

- [ ] **Step 1: Write the failing test**

In `frontend/src/tests/ReportPage.test.tsx`, assert the flagged-locations section and the facts/unknowns sections share the same full-width container:

```tsx
it('renders flagged source locations at full report width', () => {
  render(<ReportPage />);
  const flagged = screen.getByRole('heading', { name: /flagged source locations/i }).closest('section');
  const facts = screen.getByRole('heading', { name: /verified facts/i }).closest('div[class*="border-2"]');
  expect(flagged!.className).not.toMatch(/xl:col-span-7/);
  expect(flagged!.className).toMatch(/w-full|col-span-12/);
  expect(facts).not.toBeNull();
});

it('offers a working action instead of a dead diff button', () => {
  render(<ReportPage />);
  expect(screen.queryByRole('button', { name: /view diff/i })).not.toBeInTheDocument();
  expect(screen.getAllByRole('button', { name: /copy path/i }).length).toBeGreaterThan(0);
});
```

- [ ] **Step 2: Run it to confirm it fails**

Run: `cd frontend && npx vitest run src/tests/ReportPage.test.tsx`
Expected: FAIL — the section carries `xl:col-span-7` and a disabled "View Diff (unavailable)" button exists.

- [ ] **Step 3: Move and re-balance the sections**

- Lift Flagged Source Locations out of the 7-column column into its own full-width `<section>` between the hero card and the two-column grid, so it spans the same width as the hero and the Historical Evidence Correlated section.
- Move Verified Facts and Remaining Unknowns into a `grid grid-cols-1 gap-5 xl:grid-cols-2` row under it, so both are equal width and match the full-width table above.
- Replace the disabled "View Diff (unavailable)" cell with a working action: a `Copy path:line` button that writes `{file_path}:{start_line}` to the clipboard and shows a transient "Copied" state; keep the Action column narrow (`w-[10%]`).
- Re-balance the table column widths for the wider container: Path 34%, Symbol 20%, Lines 8%, Reason 28%, Action 10%.

- [ ] **Step 4: Verify visually at the demo viewport**

Run the dev servers, open a completed investigation's report with Playwright at 1366×768 and 1920×1080, and archive screenshots to `artifacts/`. Confirm: the flagged table's right edge aligns with the hero card's and with Verified Facts / Remaining Unknowns; no horizontal scrollbar inside the table container; the Action column is fully visible.

- [ ] **Step 5: Run the frontend tests and build, then commit**

Run: `cd frontend && npx vitest run && npm run build`

```bash
git add frontend/src/pages/ReportPage.tsx frontend/src/tests/ReportPage.test.tsx
git commit -m "fix(frontend): align flagged locations, facts and unknowns to the report width and drop the dead diff button"
```

---

### Task 7: The Docker stack really uses Postgres, sample_repo and Graphify

**Files:**
- Modify: `docker-compose.yml`, `docker-compose.prod.yml`
- Modify: `docker/backend.Dockerfile`
- Modify: `.env.example`, `RUN.md`, `docker/README.md`
- Test: `backend/tests/test_compose_config.py` (create — static assertions on the compose files, so the fix cannot silently regress)

**Interfaces:**
- Consumes: `Settings.investigation_repository`, `Settings.database_url`, `SAMPLE_REPO_PATH`, `BUGLENS_GRAPHIFY_DIR`, `graphify` CLI.
- Produces: `docker-compose.yml` backend environment includes `INVESTIGATION_REPOSITORY`, `SAMPLE_REPO_PATH`, `LLM_REQUEST_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`; the backend service mounts `./sample_repo:/app/sample_repo:ro` and a named volume for graphify artifacts.

- [ ] **Step 1: Write the failing compose test**

`backend/tests/test_compose_config.py`:

```python
COMPOSE = (Path(__file__).resolve().parents[2] / "docker-compose.yml").read_text(encoding="utf-8")
PROD = (Path(__file__).resolve().parents[2] / "docker-compose.prod.yml").read_text(encoding="utf-8")
DOCKERFILE = (Path(__file__).resolve().parents[2] / "docker" / "backend.Dockerfile").read_text(encoding="utf-8")


def test_dev_stack_pins_the_postgres_repository():
    assert "INVESTIGATION_REPOSITORY" in COMPOSE


def test_backend_mounts_the_sample_repo():
    assert "./sample_repo:/app/sample_repo" in COMPOSE


def test_backend_image_installs_graphify():
    assert "graphifyy" in DOCKERFILE
```

- [ ] **Step 2: Run it to confirm it fails**

Run: `pytest backend/tests/test_compose_config.py -q`
Expected: FAIL on all three.

- [ ] **Step 3: Apply the compose and image changes**

- `docker-compose.yml` backend `environment`: add `INVESTIGATION_REPOSITORY: ${INVESTIGATION_REPOSITORY:-postgres}`, `SAMPLE_REPO_PATH: /app/sample_repo`, `LLM_REQUEST_TIMEOUT_SECONDS: ${LLM_REQUEST_TIMEOUT_SECONDS:-90}`, `LLM_MAX_RETRIES: ${LLM_MAX_RETRIES:-1}`, `BUGLENS_GRAPHIFY_DIR: /app/.buglens/graphify`; add volumes `- ./sample_repo:/app/sample_repo:ro` and `- buglens_graphify:/app/.buglens/graphify`; declare `buglens_graphify` under `volumes:`.
- `docker/backend.Dockerfile`: add `"graphifyy==0.9.92"` to the `pip install` list, with a comment that this is the Graphify-Labs CLI (`github.com/Graphify-Labs/graphify`) used for real code graphs.
- `docker-compose.prod.yml`: keep `INVESTIGATION_REPOSITORY: postgres`; add the same `LLM_REQUEST_TIMEOUT_SECONDS` / `BUGLENS_GRAPHIFY_DIR` values so both stacks behave identically.
- Raise the in-process watchdog in `investigation_service.py` from 120 s to 300 s so a genuinely slow free model is not reported as a failure, and keep the 60 s HTTP-level timeout in the provider as the real bound.

- [ ] **Step 4: Run the compose test**

Run: `pytest backend/tests/test_compose_config.py -q`
Expected: PASS.

- [ ] **Step 5: Prove the OpenRouter path inside the container before trusting it**

Rebuild and bring up the production-style stack, then run the probe *inside* the backend container so the failure reason (if any) is captured rather than guessed:

```powershell
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm backend python scripts/migrate.py
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm backend python scripts/load_seeds.py --no-embed
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec backend python -c "from backend.app.core.config import get_settings as g; s=g(); print(s.investigation_repository, s.database_url, s.openrouter_model, bool(s.openrouter_api_key))"
```

Expected: `postgres postgresql+psycopg://… openrouter/free True`. If the LLM probe reports a failure, fix the named cause before continuing — do not proceed on a guess.

- [ ] **Step 6: End-to-end smoke against a fresh ticket from `sample_repo`**

Create a ticket based on a real `sample_repo` defect (for example the nested-blueprint prefix loss: `register_blueprint` dropping the `/shop` prefix, described against `sample_repo/src/tinyroute/blueprints.py` and covered by `sample_repo/tests/test_blueprints.py`) and verify, in order:

1. `POST /api/v1/investigations` returns 201 promptly.
2. `GET /api/v1/investigations/{id}` steps carry the seven real keys with non-empty summaries; the canvas shows them.
3. `GET /api/v1/investigations/{id}/report` has `source == "llm"`, `llm_calls[0].succeeded == true` with a real model name and latency, hypotheses that are prose about the defect rather than the "The report may share a pattern with…" template, and code locations naming real `sample_repo` files.
4. `GET /api/v1/investigations/{id}/graphify` returns `200 text/html` and the page shows the code graph; `GRAPH_REPORT.md` exists next to it.
5. The same rows are visible in Postgres: `SELECT status, source FROM investigations i JOIN investigation_plans p ON p.investigation_id = i.id;` and `SELECT count(*) FROM code_evidence;` are non-empty, and the data survives `docker compose restart backend`.

- [ ] **Step 7: Update docs and commit**

`RUN.md`: the two compose commands, seed loading, the Postgres verification query, and the note that the dev stack now uses Postgres by default while tests stay in-memory. `docker/README.md`: the `graphifyy` dependency and the graphify artifact volume. `.env.example`: mark `INVESTIGATION_REPOSITORY` and `SAMPLE_REPO_PATH` with their container values.

```bash
git add docker-compose.yml docker-compose.prod.yml docker/backend.Dockerfile backend/tests/test_compose_config.py \
        backend/app/services/investigation_service.py RUN.md docker/README.md .env.example
git commit -m "fix(docker): run the stack on postgres with the sample repo mounted and graphify installed"
```

---

## Task order and dependencies

`1 → 2` (provenance must persist before it is worth producing) `→ 3` (independent) `→ 4` (independent) `→ 5` (needs 1 and 3) `→ 6` (independent, do after 5 to avoid touching the same file twice) `→ 7` (needs 2, 3, 4, 5 to be worth rebuilding).

## Acceptance for the whole plan

- `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests database/tests -q` green.
- `cd frontend && npx vitest run && npm run build` green.
- Docker production-style stack: Postgres-backed investigations, real OpenRouter plan (`source=llm`) with visible model/latency, real Graphify page, canvas stages named after the work that ran.
- If any of those is unavailable at demo time, the UI says so with the reason — no template text presented as reasoning, no empty panel with no explanation.
