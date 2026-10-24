# BugLens Integrated Master Plan

**Status:** Proposed delivery sequence based on `docs/IMPLEMENTATION_AUDIT.md`, the team integration prompt, and the requested HITL tiers and frontend constraints.  
**Goal:** Extend the existing BugLens product into a project-scoped, evidence-driven investigation and release-risk system with durable human approval and honest observability.

## Product architecture

Keep one product path and give each concern a clear module interface:

```mermaid
flowchart LR
  UI[React UI] --> API[FastAPI routes]
  API --> AUTH[Identity and project access]
  API --> FLOW[Investigation workflow]
  FLOW --> RET[Existing hybrid retrieval]
  FLOW --> CODE[Code Intelligence adapter]
  FLOW --> CTX[Versioned evidence Context Pack]
  FLOW --> OBS[Prometheus adapter]
  CTX --> ANALYSIS[Evidence analysis and report]
  CTX --> RISK[Deterministic risk calculation]
  FLOW --> HITL[Persisted approval decisions]
  FLOW --> DB[(PostgreSQL)]
  PROM[Prometheus] --> OBS
  PROM --> GRAF[Grafana]
  PATCH[PatchAgent harness] --> FLOW
```

**Separation of responsibilities:**

- **Identity and project access** decides who can perform an operation on which project.
- **Investigation workflow** advances or pauses a validated investigation and records status.
- **Retrieval and Code Intelligence adapters** return evidence plus provenance and diagnostics.
- **Context Pack module** validates, bounds, versions, and persists evidence for downstream consumers.
- **Analysis module** creates evidence-linked hypotheses and recommendations; it does not decide authorization or release risk.
- **Risk module** computes deterministic scores from available signals and reports coverage and unknowns.
- **Approval module** stores an authenticated human decision and gates a specific consequential action.
- **Execution harness** proposes a diff or runs allow-listed checks under policy. It does not own the investigation or human decision.
- **Prometheus** is queried through a restricted backend adapter; **Grafana** visualizes Prometheus independently.

## Delivery principles

1. Start each coding-agent task with a focused inspection of current files and tests, not with the entire master prompt as an implementation scope.
2. Preserve working code and introduce no parallel backend, retrieval engine, workflow, or frontend.
3. Make one reviewable vertical slice per task, with explicit acceptance criteria and a bounded file/module scope.
4. Require the coding agent to report changed files, migration impact, commands run, results, and unverified behavior.
5. Review the resulting diff and runtime claims before issuing the next implementation prompt.
6. Keep uncertain or unavailable evidence explicit. Demo data must be labeled as demo data.

## Phases and gates

### Phase 0 — Baseline and decisions

**Scope:** Build a fresh, navigable codebase context pack from `backend/`, `frontend/`, and `code_intelligence/`; reconcile it with the database, retrieval, AI workflow, Docker, tests, README, `docs/MASTER.md`, `docs/CONTEXT_PACK.md`, and the gap plan. Trace actual API and UI flows. Record architecture decisions and current dependency/runtime facts. The context pack is an engineering handoff document, distinct from the versioned runtime evidence Context Pack introduced in Phase 2.

**Outputs:** `docs/BUGLENS_CURRENT_STATE_CONTEXT.md`; refreshed `docs/IMPLEMENTATION_AUDIT.md`; `docs/INTEGRATED_MASTER_PLAN.md`; route/page map; theme constraints; implementation backlog; decision records for session strategy, project/tenant scope, repository ownership, monitoring labels, data retention, checkpoint backend, and risk-score semantics.

**Acceptance gate:** Every new capability maps to an existing code path or an explicitly named missing module. No implementation begins from assumptions about Graphify output, Grafana metrics, or a LangGraph version.

### Phase 1 — Identity, projects, authorization, and first HITL review

**Scope:** Implement user identity, secure authentication/session behavior, project membership and roles, backend access checks, and frontend login/current-user/protected-route behavior. Add additive migrations and seed/development setup without assuming an empty database. Deliver HITL Tier 1: after the investigation completes, present retrieved defects, candidate code locations, hypotheses, and test observations in a Review Queue; let an authorized developer record accept/reject/needs-more-evidence with notes. Store the reviewer identity and decision separately from the AI findings. Do not make a decision automatically accepted just because the investigation completed.

**Important design choice:** Prefer a server-managed session in a Secure, HttpOnly, SameSite cookie for the browser if compatible with deployment; add CSRF defenses for state-changing cookie-authenticated requests. If choosing bearer tokens instead, document why and keep long-lived credentials out of browser local storage.

**Acceptance gate:** Tests prove unauthenticated requests are rejected where required, role permissions are enforced in backend routes/services, membership is checked for project access, and cross-project object-ID changes cannot reveal records. The post-investigation Review Queue records authenticated human decisions and displays the original AI findings unchanged. Webhook verification and health endpoints retain their explicit non-user auth behavior.

### Phase 2 — Evidence contract and Context Pack v1

**Scope:** Define Pydantic models for issue context, retrieved records, code evidence, test evidence, observability, risk signals, provenance, unknowns, limitations, and diagnostics. Include schema version, project ID, investigation ID, and pinned repository revision where available. Replace free-form asserted facts in the report path with evidence references, preserving compatibility through an explicit migration/adapter where needed.

**Persistence:** Store a bounded serialized Context Pack or normalized evidence rows with access control and retention. Do not persist entire repositories, credentials, or unnecessary personal data.

**Acceptance gate:** A report fact or analysis citation must resolve to a Context Pack evidence identifier. Tests cover schema validation, missing evidence, payload-size limits, version handling, and honest empty/unavailable states.

### Phase 3 — Code Intelligence integration

**Scope:** Create or deepen one adapter around existing localization, repository pinning, graph/Graphify, change-impact, and relevant-test discovery. Normalize only output the current implementation actually provides. Return revision, source, confidence, diagnostics, and limitations.

**Acceptance gate:** A known repository investigation produces traceable file/symbol evidence tied to a commit SHA. Missing Graphify or a failed analysis is reported as unavailable while other evidence remains usable. No relationship is fabricated and no LLM-generated graph is presented as parsed code evidence.

### Phase 4 — Durable workflow and pause/resume HITL

**Scope:** Migrate the existing investigation stages into a typed LangGraph workflow without changing the public product path. Begin with current stages and real adapters; introduce conditional edges only where decisions depend on validated state. Use a durable PostgreSQL-backed checkpointer, idempotent persistence nodes, bounded retries/timeouts, cancellation behavior, and server-generated per-investigation checkpoint identifiers.

**HITL scope:** Add Tier 2 only after Tier 1 review works: pause at a named checkpoint for human input, persist the decision and authenticated actor/project, then resume safely. Keep the decision row as the audit/authorization record; a graph checkpoint alone is not approval. Do not pause for every informational stage.

**Acceptance gate:** A paused investigation survives process restart, resumes only for an authorized user and the correct project, and does not repeat non-idempotent writes. Rejection/cancellation cannot execute the gated action. Existing API routes continue to use the same workflow and response contracts or have a documented migration.

### Phase 5 — Prometheus, Grafana, and project-scoped observability

**Scope:** Add application metrics instrumentation and compose configuration for Prometheus/Grafana. Add exporters only for a clearly defined need (host metrics vs container metrics). Provide a restricted typed backend adapter and project-to-service mapping; use allow-listed queries/metrics, bounded windows, timeouts, and freshness checks. Keep Grafana as a visualization surface and Prometheus as the query source.

**Acceptance gate:** The stack exposes actual scrape targets and records actual metric samples. RPS, CPU, memory, latency, and errors are displayed only when their source and scope are known. No-data, stale-data, and unavailable states are visible. Metric endpoints require authentication and project access; sensitive labels are not emitted.

### Phase 6 — Deterministic release-risk intelligence

**Scope:** Add a pure calculation module and typed risk report. Start with historical signals that the existing records support; add runtime anomalies only after project/service mappings and real metric baselines exist. Make score weights and thresholds configurable with provenance and version. Report score, category, evidence coverage, components, baseline/observed values, missing data, recommendations, and `NEEDS_REVIEW` when evidence is inadequate.

**Acceptance gate:** Unit tests cover normalization, weight validation, thresholds, insufficient samples, missing/stale data, and baseline comparisons. Missing metrics never count as zero risk, and high RPS alone never increases risk without a baseline/capacity comparison. Score claims are explainable and reproducible.

### Phase 7 — Integrated UI, operations, and release readiness

**Scope:** Add project switching and membership-aware pages, login/session behavior, investigation progress and approval queue, evidence-linked reports, project-scoped metrics, and risk views. Provision Grafana dashboards. Design route structure from the existing product flows and preserve current route compatibility where appropriate. Do not change the landing page. Keep all new and updated application pages in the existing BugLens visual theme, using the shared layout, navigation, typography, colors, border/shadow treatment, controls, and responsive patterns already present. Add setup docs, CI, migrations and clean-install/upgrade paths.

**Acceptance gate:** The end-to-end path works for at least two projects with different roles; users cannot cross-read or cross-write. The demo labels live, stale, simulated, and unavailable data accurately. Migration and compose paths work for both fresh and existing installations.

## Recommended implementation order

1. Phase 0 decisions and baseline.
2. Phase 1 auth/project scope.
3. Phase 2 Context Pack and citation contract.
4. Phase 3 verified Code Intelligence adapter.
5. Phase 4 workflow migration and durable HITL.
6. Phase 5 actual observability.
7. Phase 6 release-risk scoring.
8. Phase 7 integrated UI, CI, docs, and release verification.

This order establishes authorization and trustworthy evidence before adding durable orchestration or risk claims. Within each slice, implement and verify the backend contract first, then implement the frontend routes/pages against that contract. The observability adapter can be developed in parallel with workflow work only after project/service mapping and security decisions are stable. Conduct the full-project human acceptance test after all planned backend and frontend slices are integrated; do not present automated tests as a substitute for that human review.

## Human-in-the-loop roadmap

| Tier | Capability | Delivery | Rule |
|---|---|---|---|
| 1 | Human review after investigation | **Phase 1 / first HITL slice** | Review completed evidence and record a decision before findings are treated as accepted for triage. Show retrieved defects, locations, hypotheses, tests, provenance, and unknowns. |
| 2 | Pause and resume investigation | **Phase 4** | Requires durable workflow state and a supported resume mechanism. Do not emulate a pause with a UI-only status. |
| 3 | Approval before risky action | **Only when the action is genuinely wired** | Gate a real patch-apply, ticket-write, commit, or draft-PR operation. Do not add a decorative/fake gate. Existing draft-PR review gate can be tied to authenticated approval in Phase 1; do not claim it gates other actions. |
| 4 | Human correction of AI findings | **After Tier 1 is stable** | Store corrections as separate reviewer annotations; preserve the original AI output and provenance. |
| 5 | Risk-based human review | **Later, after evidence calibration** | Rules must be defensible and deterministic. Do not use uncalibrated model confidence to decide that review is unnecessary. |
| 6 | Multi-reviewer approval | **Deferred** | Add only when product roles and approval policy require separation of duties. |

## Frontend route and theme constraints

- Keep `/` and `/landing` backed by the existing `LandingPage`; do not redesign or otherwise change its content or styling.
- Inspect `frontend/src/App.tsx`, `frontend/src/components/Layout.tsx`, `frontend/src/components/light/AppShell.tsx`, `frontend/src/components/light/Sidebar.tsx`, existing page modules, and route tests before proposing route changes.
- Produce a route table in Phase 0 listing route, page, project scope, required role, data contract, and loading/empty/error/unauthorized states.
- Add login and any new project/review/risk pages as routes that use the existing authenticated application layout and established theme. Preserve working page routes unless the plan explicitly documents a migration.
- Do not use landing-page edits to implement application navigation or authentication. Authentication screens should be separate routes.
- Frontend route guards improve navigation only; backend authorization remains authoritative.

## Coding-agent prompt format

For every implementation slice, provide the agent:

1. Goal and user-visible outcome.
2. Current code paths and files to inspect first.
3. Explicit reuse constraints and files/modules not to duplicate.
4. In-scope changes and explicit out-of-scope work.
5. Data migration and compatibility requirements.
6. Security and evidence invariants.
7. Acceptance criteria and tests to add/run for that slice.
8. Required final report: changed files, migration notes, commands/results, limitations, and remaining decisions.

Do not send the whole master prompt as a single coding task. Each prompt should implement one phase slice and stop at its acceptance gate for review.

## First implementation prompt to issue after review

The first coding task should implement only the **Phase 1 identity, project authorization, and post-investigation Review Queue** after a short re-inspection of the current schema and routes. It should not add LangGraph pause/resume, Prometheus, release-risk scoring, or unrelated investigation logic. Keep the landing page unchanged. Backend contracts and authorization come first; frontend login and review routes/pages follow the stable backend contract. Keep the initial role set to roles with explicit permissions and tests.

The exact prompt should name the chosen session strategy and project data model after Phase 0 decisions. If those choices are not settled, ask the coding agent for a focused decision note before asking it to code.

## Definition of complete

The integration is complete when the existing BugLens product supports authenticated, project-scoped investigations whose versioned Context Packs contain real, traceable evidence; a durable workflow can pause and resume around recorded human decisions; actual scoped metrics feed a deterministic risk report with honest uncertainty; and the frontend exposes these capabilities without fabricating data or bypassing backend authorization. The existing landing page remains unchanged, application pages share the current theme, and a human performs the final full-project acceptance test.
