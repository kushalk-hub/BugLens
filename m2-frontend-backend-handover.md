# M2 Handover — Frontend/Backend Contract for the Demo

> **PLANNING ONLY — NO IMPLEMENTATION UNTIL THE USER APPROVES THESE DOCUMENTS.** M2: implement nothing from this handover until explicit approval. Future agents: contracts here override older plans where they conflict; conflicts are listed in §9.

**Purpose:** Everything M2 needs to serve the demo frontend without guessing. Frontend work proceeds in parallel against these contracts.

**Scope:** P0 demo path (submit → poll → report → graphify → bounded test run). **Prerequisites:** branch `feat/clean-repo-logs` @ `72f3ba4`; demo env `INVESTIGATION_REPOSITORY=memory`, `LLM_PROVIDER=heuristic`, `SAMPLE_REPO_PATH` set for locations.

## 1. Route inventory

| Method + path | Label | Evidence |
|---|---|---|
| `POST /api/v1/investigations` | **EXISTS AND VERIFIED** | `api/v1/investigations.py:18-27`; service `:55-98`; tests create/validation/planner-spy/history-persist. Sync: plans + persists during POST, returns `PENDING`. |
| `GET /api/v1/investigations/{id}` | **EXISTS AND VERIFIED** | `investigations.py:30-39`; service `:101-115`; test asserts steps present, all `PENDING`. No RUNNING transitions exist (no background worker) — P0 to add (§5). |
| `GET /api/v1/investigations/{id}/report` | **EXISTS AND VERIFIED** | `investigations.py:42-50`; service `:118-144`; e2e asserts BL-001 top location. `test_runs` always `[]` today — P0 to wire (§4). |
| `GET /api/v1/health` + `GET /health` | **EXISTS AND VERIFIED** | `api/v1/health.py:24-36`, `main.py:69-76`; tests 200/503. Frontend uses `/api/v1`. |
| `POST /api/v1/webhooks/{provider}` | **EXISTS BUT CONTRACT UNCLEAR** | Route takes `{provider}` (`webhooks.py:9-16`); `API_CONTRACTS.md` §6–7 documents `/webhooks/jira` + `/webhooks/github`. Behavior equivalent; doc paths stale. **NOT NEEDED FOR DEMO.** |
| `GET /api/v1/investigations/{id}/graphify` | **NEW REQUIRED (P0)** | No route/tests/references in backend. Proposal §3 (unchanged shape, lifecycle now fully specified). |
| Repos CRUD | **NOT NEEDED FOR DEMO** | None exist; frontend uses localStorage. Do not build. |
| Metrics/settings/telemetry APIs | **NOT NEEDED FOR DEMO** | None exist; none required. |

## 2. Critical-path contracts with schema-accurate examples

Base `settings.api_v1_prefix` = `/api/v1` exactly once. CORS from settings (default `http://localhost:5173`). No auth. UUID v4 via `parse_investigation_id` (400 + field detail). ISO-8601 UTC timestamps. Envelope `{"error":{"code","message","details":[]}}` for every non-2xx; body validation → 400 (not 422).

### `POST /investigations` → `201`
Request (`InvestigationCreateRequest`, models `:40-62`):
```json
{"title": "Child blueprint does not inherit parent prefix", "description": "BL-001 register_blueprint /shop/items", "repro_steps": null, "stack_trace": null, "source": "MANUAL", "jira_key": null, "repo_url": null, "commit_sha": null}
```
Response `InvestigationSummary`:
```json
{"id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b", "status": "PENDING", "verification_status": null, "repo_url": null, "commit_sha": null, "created_at": "2026-10-12T09:30:00Z", "updated_at": "2026-10-12T09:30:00Z"}
```
Errors: `400 VALIDATION_ERROR` e.g. `{"error":{"code":"VALIDATION_ERROR","message":"Request validation failed.","details":[{"field":"title","issue":"must not be empty"}]}}`; `500 INTERNAL_ERROR` on persistence. Note: doc §3 lists `422` for unresolvable repo/commit — service never resolves repos, so 422 is unreachable; do not depend on it.

### `GET /investigations/{id}` → `200`
```json
{"id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b", "status": "PENDING", "verification_status": null, "repo_url": null, "commit_sha": null, "steps": [{"name": "Locate code associated with the reported behavior", "status": "PENDING", "started_at": null, "finished_at": null, "error": null}], "created_at": "2026-10-12T09:30:00Z", "updated_at": "2026-10-12T09:30:00Z"}
```
Enums: `InvestigationStatus` PENDING|RUNNING|COMPLETED|BLOCKED|FAILED|NEEDS_REVIEW; `StepStatus` PENDING|RUNNING|DONE|FAILED|SKIPPED (no QUEUED/LOCKED — never emit them). Errors: `400` malformed UUID (same envelope shape with `investigation_id` field detail); `404 NOT_FOUND` `{"error":{"code":"NOT_FOUND","message":"Investigation not found.","details":[]}}`.

### `GET .../report` → `200` (nested excerpt, schema-accurate)
```json
{"investigation_id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b", "bug": {"title": "...", "description": "..."}, "commit_sha": null, "test_outcome": "NOT_RUN", "verification_status": "NEEDS_REVIEW", "review_decision": "PENDING", "facts": ["User-reported issue: ..."], "hypotheses": [{"statement": "...", "status": "PROPOSED", "confidence": null}], "unknowns": ["..."], "history_matches": [{"record_id": "...", "title": "...", "source_url": null, "source_type": "RCA", "score": 0.83, "snippet": "...", "synthetic": true, "affected_files": []}], "code_locations": [{"file_path": "sample_repo/src/tinyroute/blueprints.py", "symbol": "register_blueprint", "start_line": 17, "end_line": 29, "reason": "..."}], "test_runs": [], "limitations": ["..."], "policy_version": "v1", "generated_at": "2026-10-12T09:30:10Z"}
```
`test_runs[]` entries when wired: `{command, commit_sha, outcome: PASSED|FAILED|NOT_RUN|INCONCLUSIVE, exit_code|null, passed|failed|skipped|null≥0, duration_ms|null, stdout|stderr|error|null, started_at|finished_at|null}`.
**Report readiness with background execution:** once the background worker exists, `GET .../report` for a `RUNNING` (or `PENDING` pre-plan) investigation returns **`409 CONFLICT` + `report not ready` envelope** (per `API_CONTRACTS.md` §5); `200` only when the final report state is persisted. Frontend rule: on 409, show "Report not ready — investigation still running" + auto-retry (same poller, stops with it); on 404, "unknown investigation". **Hypotheses rule:** the Plan stage is DONE only when the report fetch returned 200 AND the investigation status is terminal; an empty `hypotheses` array on a still-running investigation means pending, never complete.

### `GET /health` → `200` / `503`
```json
{"status": "down", "version": "0.1.0", "components": {"database": "down", "llm": "unconfigured"}, "time": "2026-10-12T09:30:00Z"}
```
`components.llm`: `configured|unconfigured`; `status`: `ok|down` (doc also allows `degraded`; service emits only ok/down today).

## 3. Graphify route: full lifecycle (P0)

`GET /api/v1/investigations/{id}/graphify` — thin route, generation behind a service function reusing `export_graphify_artifacts(repo_path, outdir)` (sequence extract→cluster-only→export; outputs `graph.html`, aliased to `graphify.html` at serve time per conflict C4).

| Event | Behavior |
|---|---|
| Unknown id / bad UUID | 404 / 400 envelopes (existing helpers). |
| Artifact cached (`<base>/<id>/graphify.html` exists) | `200 text/html` immediately. |
| First request, none cached | Start generation **synchronously with a 120s cap** (single-flight per id via lock file; concurrent requests wait on the same result, max one generator per id). |
| Generation succeeds | Cache file, `200 text/html`. |
| Timeout (120s) | Abort, record `graphify: generation timed out` in persisted limitations, return `503 SANDBOX_ERROR` envelope. Frontend shows unavailable + retry. |
| Generation error (CLI missing/failed) | Record `graphify: unavailable (<reason>)` limitation, return `503` envelope. Never fail creation or the report. |
| Report interplay | Graphify failure changes only limitations + this route; `GET .../report` stays 200. |
| Error code | `SANDBOX_ERROR` verified present in `shared/errors/codes.py` (503). Persistence: limitations are part of the persisted plan/report record, so the recorded failure surfaces in `GET .../report` limitations on the next fetch. |
| Frontend timeout alignment | Browser `fetch()` probe uses an `AbortController` timeout of 150s (120s server cap + margin); on abort, treat as unavailable + retry. Retry is safe: generation is single-flight per id and idempotent (cached file wins). No duplicate generators from retry. |

**Frontend availability (reliable, no iframe JSON trap):** the app `fetch()`es the URL first — 200 + `content-type: text/html` → set iframe `src`; anything else → render the designed unavailable state and never assign the URL to the iframe. Rationale: an iframe loading a JSON error body does not reliably fire `onError`, so status must be probed out-of-band. **Required frontend change (P0):** current `GraphView.tsx` assigns `src` directly with only `onError` — add the fetch-probe + 150s abort before setting `src`.

## 4. Minimum test-execution flow (P0, bounded) — inside the background lifecycle

**Coherent lifecycle (no ambiguity):** `POST /investigations` validates → persists the record → returns `201` promptly and never waits for tests. An approved background mechanism then executes stages in order (retrieve → localize → graphify → test → verify → persist report), writing step transitions, test results, errors, and final report state to the repository as each completes. The test run below is one stage of that mechanism, not part of the POST request path.

The milestone requires one real run; the runner exists (`test_runner/runner.py:89` — allowlist-validated, 60s timeout, `TestRun` with exit code/counts/timings/output). Wire the minimum:

1. In the background stage (not the POST handler): if `SAMPLE_REPO_PATH` is a directory, run **exactly** `pytest tests/test_blueprints.py -q` with cwd = repo root (verified: `sample_repo/tests/test_blueprints.py` exists; allowlisted shape per `allowlist.py`; no user-supplied flags in demo). Mark the Test stage RUNNING before, DONE/FAILED after. **Path separation (verified):** repo root is `sample_repo` (contains `tests/`); symbol source is `sample_repo/src/tinyroute`. Localization target rule: `<SAMPLE_REPO_PATH>/src/tinyroute` when that subdir exists, else `SAMPLE_REPO_PATH` itself — so `SAMPLE_REPO_PATH=sample_repo` serves both (tests run at root, symbols resolve to the subdir), and existing tests that set the full subpath keep working.
2. Persist via **new** `save_test_runs`/`get_test_runs` on the repository base + both implementations (same pattern as `save_code_locations`; Postgres table decision: reuse existing `test_runs`-shaped storage if schema has it, else extend — M2 to confirm against `database/schema.sql`).
3. Report returns persisted runs; `test_outcome` derives from runs (FAILED if any FAILED, PASSED if all PASSED, else NOT_RUN); runner error/timeout → `INCONCLUSIVE` run + limitation, never a crash, never a fake pass.
4. Keep the hermetic default: tests run with env unset → runner skipped → `test_runs: []` + existing honest-report test stays green.

## 5. Background + seeding (P0 elevations)

- **Background execution + persisted transitions: P0 everywhere in these documents** (oracle #5 critical path). The reduced-scope fallback (sync PENDING + explicit banner) is **proposed, not approved** — it may be used only with explicit project-owner sign-off, and if used, the demo does **not** satisfy the "observe investigation progress" acceptance criterion; that gap must be stated in the demo script. No simulated progress in either case.
- **Seed loading elevated to P0** (was P1): the demo's history section needs a positive BL-001 match, so M3's seed-load + verify is P0. If the corpus has no match, the honest-empty path (`[]` + limitation) is the accepted fallback — but then the demo shows the empty state, not a match.

## 6. Field mapping

Badges ← statuses; `StepList` ← `steps[]`; `EvidenceCard`+`SyntheticTag` ← `history_matches[]`; locations ← `code_locations[]`; `TestRunItem` ← `test_runs[]`; `GraphView.src` ← §3 URL or `null`; facts/hypotheses/unknowns/limitations ← same-named arrays (limitations always rendered).

## 7. Security and reliability

UUID validation before path derivation; artifact dir fixed server-side, `..`/separators rejected; never echo server paths or secret values (var names only); untrusted repo/Jira/log content rendered as text; **iframe sandbox least-privilege: `sandbox="allow-scripts"`** (drop `allow-same-origin`; current `GraphView.tsx:56` has both). Verify pan/zoom still works in rehearsal — if the export requires same-origin (verify, don't assume), re-add it with a one-line justification in the handover. Test execution only via allowlist, repo-confined cwd, 60s timeout.

## 8. Change list

**P0 (all demo-blocking):** §3 route + lazy cached generation + alias; §4 test-run wiring + repo methods + report mapping; **background worker + real persisted step transitions** (genuine progression is required; without it polling cannot demonstrate progress); keep hermetic tests green; route tests (200 content-type, 404 id, 400 UUID, 404/503 artifact states, creation immune to graphify/test failure); seed-load verify (M3).
**P1:** seed corpus depth; dialog/canvas polish.
**P2:** repos CRUD, metrics/settings APIs, live-LLM tests, sandbox Docker.

## 6b. Repository selection vs backend target (explicit, no implied connection)

The frontend repository catalogue (localStorage) and the backend analysis target (`SAMPLE_REPO_PATH` env) are **separate and unconnected**. Repository cards are an informational local catalogue for the demo: creating or selecting a card does **not** change which repository the backend analyzes or tests. The backend target is fixed by server configuration. Do not imply otherwise in UI copy, and do not send card paths to any endpoint. Connecting selection → backend target would require a new API + path-validation design and is out of demo scope.

## 9. Smoke commands (PowerShell; env first, fresh investigation)

```powershell
# Prerequisite: repo root layout (localization resolves src/tinyroute under it)
Test-Path sample_repo/src/tinyroute/blueprints.py
Test-Path sample_repo/tests/test_blueprints.py
$env:INVESTIGATION_REPOSITORY = "memory"
$env:LLM_PROVIDER = "heuristic"
$env:SAMPLE_REPO_PATH = "sample_repo"
Start-Job { .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000 } | Out-Null
Start-Sleep 3
Invoke-RestMethod http://localhost:8000/api/v1/health
$inv = (Invoke-RestMethod -Method Post http://localhost:8000/api/v1/investigations -ContentType "application/json" -Body '{"title":"Child blueprint does not inherit parent prefix","description":"BL-001 register_blueprint /shop/items"}').id
Invoke-RestMethod http://localhost:8000/api/v1/investigations/$inv
(Invoke-RestMethod http://localhost:8000/api/v1/investigations/$inv/report).code_locations | ForEach-Object { $_.symbol }
Invoke-WebRequest -Method Head http://localhost:8000/api/v1/investigations/$inv/graphify | Select-Object StatusCode, @{n="Content-Type";e={$_.Headers["Content-Type"]}}
```
Expect: health 200/503 by DB state; POST 201; status 200 with steps; symbols include `register_blueprint`; graphify 200 `text/html` once §3 lands (404 envelope before). (POSIX one-liners replaced: dev machine is Windows PowerShell.)

## 10. Gaps / unresolved (explicit human sign-off needed)

1. Step→7-stage keyword rules (frontend §3): M2 must verify against actual planner outputs before frontend codes the mapping; unknown names keep the honest fallback. Open.
2. Reduced-scope fallback (sync PENDING + banner): PROPOSED, not approved. Owner must approve or it cannot be used; without it, unmet progress criterion must be stated in the demo script. Open.
3. `422` unimplemented — implement repo/commit resolution or remove from doc. Open.
4. Webhook path shape (`/{provider}` vs doc) — stale doc, out of scope. Noted.
5. Postgres `test_runs`/`code_evidence` round-trips untested here (no driver); InMemory tested. Demo uses in-memory; do not present as Postgres validation. Noted.
6. Generation timeout (120s) + per-id lock mechanism. Proposed; confirm.
7. Demo test command (`pytest tests/test_blueprints.py -q`, cwd repo root). Proposed; confirm.
8. Localization target rule (`<root>/src/tinyroute` when present, else root). Proposed; M4/test update compatible (existing tests set full subpath; rule falls through correctly). Confirm.
