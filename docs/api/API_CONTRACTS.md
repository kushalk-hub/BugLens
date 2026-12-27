# BugLens — API Contracts

> **Status:** Partially implemented. `GET /api/v1/health`, `POST /api/v1/investigations`,
> `GET /api/v1/investigations/{id}`, `GET /api/v1/investigations/{id}/report`, and the Jira/GitHub
> webhook endpoints exist. The models are the frozen target contract for Milestone 1 onward.

- **Base path:** `/api/v1`
- **Content type:** `application/json; charset=utf-8`
- **Identifiers:** UUID v4
- **Timestamps:** ISO 8601 with UTC offset, e.g. `2026-10-12T09:30:00Z`
- **Source of truth:** the Pydantic models in [`../../shared/api_contracts/`](../../shared/api_contracts/)
  and the enums in [`../../shared/enums/`](../../shared/enums/). This document explains them.

---

## 1a. Authentication and project scope

Browser routes use a server-side session. `POST /api/v1/auth/login` accepts an email and
password, returns the user, authorized projects, and a CSRF token, and sets an HttpOnly session
cookie plus a readable CSRF companion cookie. `GET /api/v1/auth/me` refreshes the client session
after a page reload. Mutating authenticated routes require `X-CSRF-Token`; `POST
/api/v1/auth/logout` revokes the session. Public registration is disabled; the first administrator
is created with `scripts/bootstrap_admin.py` after migration.

`GET /api/v1/projects` lists only the caller's memberships. Investigation creation, search,
metrics, investigation listing, reports, graph artifacts, and review decisions are project-scoped.
The caller must provide `project_id` when they belong to more than one project. Unauthorized
project IDs are returned as not found to avoid confirming their existence.

## 1. Shared status enums

These are defined once in `shared/enums/status.py` and must not be re-declared anywhere else.

### InvestigationStatus

| Value | Meaning |
|---|---|
| `PENDING` | Created, not yet started |
| `RUNNING` | At least one step is in progress |
| `COMPLETED` | All steps finished; a verification status was produced |
| `BLOCKED` | A required step could not run (sandbox, quota, policy) |
| `FAILED` | The system itself errored unexpectedly |
| `NEEDS_REVIEW` | Results exist; a human must decide before anything proceeds |

### StepStatus

| Value | Meaning |
|---|---|
| `PENDING` | Not started |
| `RUNNING` | In progress |
| `DONE` | Finished successfully |
| `FAILED` | Errored; run continues where possible |
| `SKIPPED` | Intentionally not run (prerequisite missing) |

### TestOutcome

| Value | Meaning |
|---|---|
| `PASSED` | Tests ran and all passed |
| `FAILED` | Tests ran and at least one failed |
| `NOT_RUN` | No test was executed |
| `INCONCLUSIVE` | Ran but result is ambiguous (e.g. collection error, timeout) |

### TestOutcomeDetail (new in Phase 2)

Per-test outcome detail from JUnit XML, attached to `TestRun.per_test`.

| Field | Type | Notes |
|---|---|---|
| `node_id` | string | pytest-style node id, e.g. `tests.test_blueprints::TestNestedBlueprintPrefix::test_child_inherits_parent_prefix` |
| `status` | string | One of `passed`, `failed`, `skipped`, `error` |
| `duration_ms` | integer \| null | Test duration in milliseconds |
| `message` | string \| null | Failure/error/skip message if applicable |

### VerificationStatus

| Value | Meaning |
|---|---|
| `VERIFIED` | Evidence and policy support the claim |
| `NOT_VERIFIED` | Evidence and policy do not support the claim |
| `NEEDS_REVIEW` | Insufficient or conflicting evidence; a human must decide |
| `BLOCKED` | The verification run could not execute (timeout, repo missing, sandbox down, or candidate patch could not be applied) |

> **Rule:** verification status is computed by a deterministic function. A passing test alone never
> yields `VERIFIED`. `BLOCKED` indicates that setup/application prevented the test run, not a
> judgment on the fix.

### ReviewDecision

| Value | Meaning |
|---|---|
| `PENDING` | Awaiting a human decision |
| `APPROVED` | Human accepted the report/proposal |
| `REJECTED` | Human rejected it |
| `CHANGES_REQUESTED` | Human asked for changes |

### Other enums

- **SourceType**: `MANUAL`, `JIRA`, `GITHUB_ISSUE`, `GITHUB_PR`, `CONFLUENCE`, `RCA`
- **EvidenceType**: `HISTORY`, `CODE`, `TEST`, `DOCUMENT`
- **HypothesisStatus**: `PROPOSED`, `SUPPORTED`, `CONTRADICTED`, `UNKNOWN`
- **WebhookProvider**: `JIRA`, `GITHUB`

### InvestigationPlan (internal workflow contract)

The offline investigation planner returns this shared model; it is not an HTTP response.
`facts` describe only user-reported statements or evidence supplied to the planner. They do
not imply independent verification. `hypotheses` contain proposed explanations, `steps` stay
in execution order with `PENDING` status, and `unknowns` record information that was not
provided or verified. This is a coordinated contract change and requires review from all module
owners before merging.

```json
{
  "facts": ["User-reported issue: Payment total is incorrect."],
  "hypotheses": [],
  "steps": [
    { "name": "Reproduce the reported behavior", "status": "PENDING" },
    { "name": "Inspect relevant code", "status": "PENDING" },
    { "name": "Run relevant tests after identifying a candidate explanation", "status": "PENDING" }
  ],
  "unknowns": ["The root cause has not been independently verified."],
  "source": "heuristic"
}
```

---

## 2. Error model

Every non-2xx response uses one envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable summary.",
    "details": [
      { "field": "title", "issue": "must not be empty" }
    ]
  }
}
```

`details` is optional and may be `[]`.

Request-body and path/query validation failures are translated into this same envelope by the
backend's `RequestValidationError` handler (`backend/app/main.py`), so clients only ever parse one
error shape. Body validation returns `400 VALIDATION_ERROR` with one `details` entry per field.

### Error codes

| HTTP | code | When |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Request failed Pydantic validation |
| 401 | `UNAUTHORIZED` | Missing/invalid credentials or webhook signature |
| 404 | `NOT_FOUND` | Unknown investigation id (or report not ready) |
| 409 | `CONFLICT` | Duplicate (e.g. idempotent webhook already processed) |
| 422 | `UNPROCESSABLE_ENTITY` | Semantically invalid (e.g. unknown repo/commit) |
| 429 | `RATE_LIMITED` | Upstream/LLM quota exhausted |
| 502 | `UPSTREAM_ERROR` | Jira/Confluence/GitHub/LLM failure |
| 503 | `SANDBOX_ERROR` | Test sandbox unavailable |
| 500 | `INTERNAL_ERROR` | Unexpected server error |

Codes live in `shared/errors/codes.py` and are raised as `BugLensError(code, message, http_status, details)`.

---

## 3. `POST /api/v1/investigations`

Submit a bug report and start an investigation.

### Request body — `InvestigationCreateRequest`

| Field | Type | Req. | Validation |
|---|---|---|---|
| `title` | string | ✅ | 1–200 chars, not blank |
| `description` | string | ✅ | 1–10 000 chars |
| `repro_steps` | string \| null | ➖ | ≤ 5 000 chars |
| `stack_trace` | string \| null | ➖ | ≤ 20 000 chars |
| `source` | `SourceType` | ➖ | default `MANUAL` |
| `jira_key` | string \| null | ➖ | ≤ 50 chars, pattern `^[A-Z][A-Z0-9]+-\d+$` |
| `repo_url` | string \| null | ➖ | valid URL if provided |
| `commit_sha` | string \| null | ➖ | 7–40 hex chars if provided |

```json
{
  "title": "Payment total is incorrect when coupon and discount are combined",
  "description": "Applying a 10% discount and a 10% coupon to a 100 subtotal returns the wrong total.",
  "repro_steps": "1. Add items worth 100\n2. Apply a 10% discount\n3. Apply a 10% coupon",
  "stack_trace": null,
  "source": "MANUAL",
  "jira_key": "PAY-142",
  "repo_url": "https://github.com/example/shop",
  "commit_sha": "a1b2c3d"
}
```

### Response — `201 Created` — `InvestigationSummary`

```json
{
  "id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b",
  "status": "PENDING",
  "verification_status": null,
  "repo_url": "https://github.com/example/shop",
  "commit_sha": "a1b2c3d",
  "created_at": "2026-10-12T09:30:00Z",
  "updated_at": "2026-10-12T09:30:00Z"
}
```

**Target behaviour:** validates → persists `investigations` + `bug_reports` → returns immediately →
runs the workflow in the background.

**Demo deviation:** this MVP runs the deterministic offline planner synchronously during
creation, persists the investigation, its plan and retrieved evidence in PostgreSQL, and makes
the report available as soon as creation returns. The response remains `PENDING` because code
analysis and test execution have not run. History retrieval *is* integrated: the report's
`history_matches` are populated from the hybrid search (semantic + keyword + fuzzy).

### Errors

| Status | code | Cause |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Missing/short `title`, oversized fields, bad `jira_key` |
| 422 | `UNPROCESSABLE_ENTITY` | `repo_url`/`commit_sha` cannot be resolved |
| 500 | `INTERNAL_ERROR` | Persistence failure |

---

## 4. `GET /api/v1/investigations/{investigation_id}`

Retrieve status, step progress, and summary results. Used for polling.

`steps` are the **backend's own lifecycle stages**, not the planner's step list.
They are addressed by `key` in the order the stages actually run, and each carries
a `summary` of what it produced.

### Path params

| Param | Type | Validation |
|---|---|---|
| `investigation_id` | UUID | valid UUID v4 |

### Response — `200 OK` — `InvestigationStatusResponse`

```json
{
  "id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b",
  "status": "RUNNING",
  "verification_status": null,
  "repo_url": "https://github.com/example/shop",
  "commit_sha": "a1b2c3d",
  "steps": [
    { "key": "submit",    "name": "Submit Bug",       "status": "DONE",    "summary": "Created via POST /investigations (201).", "started_at": "2026-10-12T09:30:00Z", "finished_at": "2026-10-12T09:30:00Z", "error": null },
    { "key": "retrieve",  "name": "Retrieve History",  "status": "DONE",    "summary": "3 historical matches · top score 0.91", "started_at": "2026-10-12T09:30:01Z", "finished_at": "2026-10-12T09:30:03Z", "error": null },
    { "key": "localize",  "name": "Localize Code",     "status": "DONE",    "summary": "2 code locations across 1 file", "started_at": "2026-10-12T09:30:03Z", "finished_at": "2026-10-12T09:30:04Z", "error": null },
    { "key": "plan",      "name": "Plan Hypotheses",   "status": "DONE",    "summary": "source=llm · nvidia/nemotron-3:free · 2.4s", "started_at": "2026-10-12T09:30:04Z", "finished_at": "2026-10-12T09:30:07Z", "error": null },
    { "key": "graph",     "name": "Code Graph",        "status": "DONE",    "summary": "21 files · 118 symbols · 184 edges · Graphify-Labs", "started_at": "2026-10-12T09:30:07Z", "finished_at": "2026-10-12T09:30:10Z", "error": null },
    { "key": "tests",     "name": "Run Tests",         "status": "SKIPPED", "summary": "Skipped: SAMPLE_REPO_PATH is unset or unavailable.", "started_at": "2026-10-12T09:30:10Z", "finished_at": "2026-10-12T09:30:10Z", "error": "SAMPLE_REPO_PATH is unset or unavailable" },
    { "key": "report",    "name": "Evidence Report",   "status": "RUNNING", "summary": null, "started_at": "2026-10-12T09:30:10Z", "finished_at": null, "error": null }
  ],
  "created_at": "2026-10-12T09:30:00Z",
  "updated_at": "2026-10-12T09:30:10Z"
}
```

| Field | Notes |
|---|---|
| `key` | One of `submit`, `retrieve`, `localize`, `plan`, `graph`, `tests`, `report`. Execution addresses stages by key, so a planner's step list can never shift progress onto the wrong label. |
| `name` | The canvas's stage label. |
| `status` | `PENDING` / `RUNNING` / `DONE` / `SKIPPED` / `FAILED`. |
| `summary` | What the stage produced, in the reader's words (`null` until it finishes). |
| `started_at` / `finished_at` | Wall-clock stage timings, not LLM timings. |
| `error` | Set when the stage was skipped or failed; `null` otherwise. |

Records created before `key`/`summary` existed return steps without them; readers
then fall back to name matching, so old investigations stay renderable.

### Errors

| Status | code | Cause |
|---|---|---|
| 400 | `VALIDATION_ERROR` | malformed UUID |
| 404 | `NOT_FOUND` | no such investigation |

---

## 5. `GET /api/v1/investigations/{investigation_id}/report`

Retrieve the structured report.

### Response — `200 OK` — `ReportResponse`

The response includes a persisted `context_pack` (`buglens.context-pack.v1`) containing typed issue,
historical evidence, code context, observability state, risk-signal state, unknowns, provenance,
and limitations. Historical and code evidence are bounded in the pack; unavailable metrics and
unconfigured risk scoring are explicitly labelled rather than represented as zero-valued evidence.
The project review queue is `GET /api/v1/projects/{project_id}/review-queue`. A reviewer records
`APPROVED`, `REJECTED`, or `CHANGES_REQUESTED` through `POST
/api/v1/investigations/{investigation_id}/review`; decisions are attributed to the authenticated
user and persist with notes. Review approval does not apply a patch or write to an external ticket.

```json
{
  "investigation_id": "3f9c1e2a-7b4d-4e6f-9a10-2c3d4e5f6a7b",
  "bug": {
    "title": "Payment total is incorrect when coupon and discount are combined",
    "description": "Applying a 10% discount and a 10% coupon to a 100 subtotal returns the wrong total."
  },
  "commit_sha": "a1b2c3d",
  "test_outcome": "FAILED",
  "verification_status": "NOT_VERIFIED",
  "review_decision": "PENDING",
  "facts": [
    "Command \"pytest tests/ -q\" exited with code 1 at commit a1b2c3d (1 failed, 12 passed).",
    "calculate_total is defined in shop/pricing.py lines 24 to 41."
  ],
  "hypotheses": [
    { "statement": "The coupon may be computed on the original subtotal instead of the discounted total.", "status": "PROPOSED", "confidence": 0.6 }
  ],
  "unknowns": [
    "Behaviour with partial refunds was not tested.",
    "No candidate patch was proposed."
  ],
  "history_matches": [
    {
      "record_id": "9d2b...",
      "title": "PAY-108 coupon and discount ordering",
      "source_url": "confluence://RCA/PAY-108",
      "source_type": "RCA",
      "score": 0.83,
      "snippet": "Coupon was applied before the discount, inflating the total...",
      "synthetic": true,
      "affected_files": ["shop/pricing.py"],
      "external_id": "PAY-108",
      "space": null,
      "component": "pricing",
      "section": "Root cause",
      "root_cause": "The coupon was computed on the pre-discount subtotal.",
      "resolution": "Apply the discount before the coupon.",
      "source_modified_at": "2026-09-02T11:04:00Z",
      "rerank_score": null
    }
  ],
  "code_locations": [
    {
      "file_path": "shop/pricing.py",
      "symbol": "calculate_total",
      "start_line": 24,
      "end_line": 41,
      "reason": "name matches 'total'; listed in RCA PAY-108"
    }
  ],
  "test_runs": [
    {
      "command": "pytest tests/ -q",
      "commit_sha": "a1b2c3d",
      "outcome": "FAILED",
      "exit_code": 1,
      "passed": 12,
      "failed": 1,
      "skipped": 0,
      "duration_ms": 1840,
      "stdout": "...",
      "stderr": "",
      "error": null,
      "started_at": "2026-10-12T09:30:07Z",
      "finished_at": "2026-10-12T09:30:09Z",
      "per_test": [
        { "node_id": "tests.test_pricing::test_calculate_total", "status": "failed", "duration_ms": 45, "message": "assert 110 == 100" },
        { "node_id": "tests.test_pricing::test_discount", "status": "passed", "duration_ms": 12 }
      ]
    }
  ],
  "limitations": [
    "History matches are synthetic and do not prove a shared root cause.",
    "No code location reached high confidence."
  ],
  "candidate_diff": null,
  "impact": null,
  "gpt2_draft": {
    "status": "GENERATED",
    "model": "gpt2",
    "provider": "local_gpt2",
    "draft": "Preliminary local GPT-2 prose draft; not evidence of root cause.",
    "disclaimer": "Generated by a small local language model for reading comfort only; not authoritative.",
    "latency_ms": 2897.8
  },
  "workflow_trace": [
    { "node": "understand_bug", "status": "DONE" },
    { "node": "retrieve_history", "status": "DONE" },
    { "node": "detect_duplicates", "status": "DONE" },
    { "node": "localize_code", "status": "DONE" },
    { "node": "analyze_observability", "status": "DONE" },
    { "node": "generate_rca_fix", "status": "DONE" },
    { "node": "gpt2_draft_generation", "status": "DONE" },
    { "node": "validate_draft_output", "status": "DONE" },
    { "node": "build_report", "status": "DONE" }
  ],
  "policy_version": "v1",
  "generated_at": "2026-10-12T09:30:10Z"
}
```

`gpt2_draft` is always labelled as a preliminary draft and never supplies facts, scores,
classifications, impact edges, or verification verdicts. `workflow_trace` records the executed
LangGraph nodes (persisted as a sidecar at `.buglens/workflow/{investigation_id}.json` as well as
on the report).

### Errors

| Status | code | Cause |
|---|---|---|
| 400 | `VALIDATION_ERROR` | malformed UUID |
| 404 | `NOT_FOUND` | no such investigation |
| 409 | `CONFLICT` | report not ready yet (investigation still `RUNNING`) |

> When the report is not ready, return `409 CONFLICT` with message
> `"report not ready; investigation status is RUNNING"`.

> **MVP timing:** because planning is synchronous, this demo does not expose an intermediate
> `RUNNING` state; the report is available after `POST /api/v1/investigations` returns. A 404 for
> an unknown ID uses the standard error envelope. Reports show real `history_matches` when the
> corpus is populated, `NOT_RUN` tests, `NEEDS_REVIEW`, `PENDING`, empty unprovided code/test
> evidence, and the static limitations for the code-localization/test-execution steps that are
> not yet integrated.

---

## 6. `POST /api/v1/webhooks/jira`

Receive Jira webhook events. **Untrusted input** — verify signature, store, process idempotently.

### Headers

| Header | Required | Notes |
|---|---|---|
| `X-Hub-Signature` | ✅ (when secret configured) | HMAC-SHA256 of raw body, `sha256=<hex>` |
| `X-Atlassian-Webhook-Identifier` | recommended | used as idempotency key |
| `X-Event-Key` | recommended | e.g. `jira:issue_created` |

### Request body

Raw Jira event JSON (store verbatim in `webhook_events.payload`).

```json
{ "webhookEvent": "jira:issue_created", "issue": { "key": "PAY-142", "fields": { "summary": "..." } } }
```

### Response — `202 Accepted`

```json
{ "status": "accepted", "event_id": "evt_8f1c2d", "duplicate": false }
```

### Errors

| Status | code | Cause |
|---|---|---|
| 401 | `UNAUTHORIZED` | missing/invalid signature |
| 409 | `CONFLICT` | duplicate event already processed (`duplicate: true` optional) |
| 400 | `VALIDATION_ERROR` | malformed payload |

---

## 7. `POST /api/v1/webhooks/github`

Receive GitHub webhook events.

### Headers

| Header | Required | Notes |
|---|---|---|
| `X-Hub-Signature-256` | ✅ (when secret configured) | `sha256=<hex>` HMAC of raw body |
| `X-GitHub-Event` | ✅ | e.g. `issues`, `pull_request` |
| `X-GitHub-Delivery` | ✅ | idempotency key |

### Response — `202 Accepted`

```json
{ "status": "accepted", "event_id": "7c1a2b3d", "duplicate": false }
```

Errors: same as Jira (`401` bad signature, `409` duplicate, `400` malformed).

> **Idempotency:** `webhook_events` has a unique constraint on `(provider, external_event_id)`.
> A repeat delivery returns `409 CONFLICT` (or `202` with `duplicate: true`) — never reprocess.

---

## 8. `GET /api/v1/health`

Liveness/readiness for the app and its dependencies. **Implemented.**

### Response — `200 OK`

```json
{
  "status": "ok",
  "version": "0.1.0",
  "components": {
    "database": "ok",
    "llm": "unconfigured"
  },
  "time": "2026-10-12T09:30:00Z"
}
```

- `status`: `ok` | `degraded` | `down`
- `components.database`: `ok` | `down`
- `components.llm`: `configured` | `unconfigured`

Returns `503` with `status: "down"` if the database is unreachable.

---

## 8b. `GET /api/v1/metrics`

Aggregated counts over **real** investigations. Implemented. An empty database
returns a zero-valued `200` so the UI can render an honest empty state; no
metric in this payload is ever extrapolated or fabricated.

### Response — `200 OK`

```json
{
  "total": 3,
  "by_status": { "COMPLETED": 2, "FAILED": 1 },
  "test_outcomes": { "FAILED": 2 },
  "avg_duration_ms": 42000,
  "generated_at": "2026-10-17T09:00:00Z"
}
```

- `total`: number of investigations in the store.
- `by_status`: counts keyed by `InvestigationStatus` values; only observed
  statuses appear (absent key = zero occurrences).
- `test_outcomes`: counts keyed by `TestOutcome` values across every recorded
  test run; only observed outcomes appear.
- `avg_duration_ms`: mean of `updated_at − created_at` for terminal records
  (`COMPLETED`/`BLOCKED`/`FAILED`/`NEEDS_REVIEW`), rounded; `null` when no
  terminal record exists. This is wall-clock run time, not LLM time.

---

## 8c. `GET /api/v1/investigations/{investigation_id}/graphify/meta`

Metadata for the generated graphify artifact. Returns `200 {available: false}` for an
existing investigation whose artifact has not been (or could not be) generated; returns
the standard 404 error envelope for an unknown investigation id. Counts are read from
the artifact's own `graph.json`, so they can never disagree with the rendered page.

Two renderers can produce the page, and `origin` says which one did:

| `origin` | Artifact | Counts read from |
|---|---|---|
| `graphify-labs` | the real Graphify-Labs CLI output | `nodes` (symbols), `links` (edges), distinct `nodes[].source_file` (files) |
| `buglens` | the built-in fallback renderer | `stats` object, `truncated`, `dropped_symbols`, `dropped_files` |
| `unknown` | an artifact written before `origin` existed | whichever shape the file has |

The report never presents one as the other: when `buglens` produced the page, a
`graphify: ...` limitation naming the reason for the fallback is present in the report.

### Response — `200 OK` — `GraphifyMetaResponse`

```json
{
  "available": true,
  "origin": "graphify-labs",
  "schema_version": "graphify-labs",
  "files": 21,
  "symbols": 118,
  "edges": 184,
  "invalid_files": 0,
  "truncated": false,
  "dropped_symbols": 0,
  "dropped_files": 0
}
```

- `available`: `true` iff `graphify.html` exists for this investigation.
- `origin`: which renderer produced the page (see the table above).
- `schema_version`: `graphify-labs` for the real CLI artifact, `buglens.repo-graph.v1`
  for the fallback renderer (taken from the artifact's own `schema` field when present).
- `files` / `symbols` / `edges` / `invalid_files`: counts from the artifact. For the
  fallback renderer these come from `graph.json.stats`, computed **after** edge cleanup
  during truncation; `invalid_files` counts files that failed to read or parse (not
  truncation drops). The real Graphify artifact reports `invalid_files: 0` because it
  records no equivalent field.
- `truncated`: `true` when the graph exceeded the 2000-node cap and was truncated
  (fallback renderer only; the real Graphify artifact is untruncated).
- `dropped_symbols` / `dropped_files`: counts of nodes removed by truncation
  (symbols first, then files). Removed nodes' edges are also removed.

### Errors

| Status | code | Cause |
|---|---|---|
| 404 | `VALIDATION_ERROR` | unknown investigation id |

---

## 8d. `GET /api/v1/investigations/{investigation_id}/graphify/report`

Graphify-Labs' own `GRAPH_REPORT.md` for an investigation, as `text/markdown`.

Returned verbatim rather than re-rendered as cards: it is Graphify's report, not a
BugLens structure, and restyling it would imply we produced those insights.

### Errors

| Status | code | Cause |
|---|---|---|
| 404 | `VALIDATION_ERROR` | unknown investigation id |
| 404 | `NOT_FOUND` | no Graphify-Labs report exists — the built-in renderer writes none, so an investigation whose page is the fallback has no report |

The two 404 causes share a `code`; the `message` says which. The frontend treats
"no report" as an explicit state and says so, rather than rendering an empty panel.

---

## 9. `POST /api/v1/search`

Query the hybrid retrieval pipeline directly, without creating an
investigation. **Implemented.**

Runs vector + keyword + fuzzy retrieval, fuses them with weighted RRF and
(optionally) reranks. The response reports *how* the ranking was produced, so a
failed retriever or an unavailable source is never mistaken for "no matches".

### Request body — `SearchRequest`

```json
{
  "query": "payment total incorrect when coupon and discount are combined",
  "sources": ["jira", "rca"],
  "top_k": 10,
  "investigation_id": null
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `query` | string | yes | 1–4000 chars after trimming; whitespace-only is rejected |
| `sources` | `SourceType[]` | no | Case-insensitive (`"jira"` ≡ `"JIRA"`); max 6; unknown values → 400; `null` = search everything |
| `top_k` | int | no | default `10`, range 1–50 |
| `investigation_id` | uuid string | no | when set, matched documents are recorded as `source_references` for that investigation |

Unknown fields are rejected (`extra: "forbid"`).

### Response — `200 OK` — `SearchResponse`

```json
{
  "query": "payment total incorrect when coupon and discount are combined",
  "results": [
    {
      "record_id": "9d2b...",
      "title": "PAY-108 coupon and discount ordering",
      "source_url": "confluence://RCA/PAY-108",
      "source_type": "RCA",
      "score": 0.83,
      "snippet": "Coupon was applied before the discount, inflating the total...",
      "synthetic": true,
      "affected_files": ["shop/pricing.py"],
      "external_id": "PAY-108",
      "space": null,
      "component": "pricing",
      "section": "Root cause",
      "root_cause": "The coupon was computed on the pre-discount subtotal.",
      "resolution": "Apply the discount before the coupon.",
      "source_modified_at": "2026-09-02T11:04:00Z",
      "rerank_score": null
    }
  ],
  "retrieval_methods": ["vector", "keyword", "fuzzy"],
  "reranker": "disabled",
  "embedding_backend": "pgvector+sentence-transformers/all-MiniLM-L6-v2",
  "sources_requested": ["JIRA", "RCA"],
  "sources_searched": ["JIRA", "RCA"],
  "sources_unavailable": {},
  "fused_candidates": 24,
  "failures": [],
  "elapsed_ms": 18,
  "generated_at": "2026-10-12T09:30:00Z"
}
```

- `results[].score` — normalised weighted-RRF fusion score in `[0, 1]`, comparable across sources. Never overwritten by the reranker.
- `results[].rerank_score` — only non-null when a reranking stage actually ran; it lives on the reranker's own scale.
- `results[].section` — heading of the best-matching chunk (section-level attribution).
- `retrieval_methods` — retrievers that ran, even if they contributed no hits.
- `reranker` — `disabled` | `cross_encoder` | `lexical_fallback` | `unavailable` | `not_applicable`. `lexical_fallback` is explicitly *not* a cross-encoder.
- `embedding_backend` — `pgvector+<model>` or `tfidf-fallback`.
- `sources_searched` / `sources_unavailable` — a requested source with an empty index and no configured integration appears in `sources_unavailable` with a human-readable reason instead of silently returning zero rows.
- `failures` — human-readable `method: reason` strings; also includes unavailable sources and reranker problems. An empty `results` with non-empty `failures` means something broke, not that nothing matched.

### Errors

| Status | code | Cause |
|---|---|---|
| 400 | `VALIDATION_ERROR` | empty/whitespace query, unknown source, out-of-range `top_k`, unknown field |
| 503 | `UPSTREAM_ERROR` | the search index could not be reached |

---

## 10. Consistency rules

1. Every endpoint returns either a documented success model or the error envelope.
2. The frontend imports types generated from `shared/api_contracts/`; it does not redefine them.
3. Adding/removing/renaming any field requires updating this document in the same PR.
4. New status values are added to `shared/enums/` first, then used everywhere.
5. `null` is used for "not yet available"; empty collections are `[]`, never `null`.
