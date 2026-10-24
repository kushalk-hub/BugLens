# BugLens Integration Audit

**Audit date:** 2026-10-24  
**Purpose:** Establish a code-verified baseline for the proposed authentication, project isolation, Code Intelligence, LangGraph, Context Pack, Prometheus/Grafana, and release-risk work.

This audit reflects the repository state inspected on the date above. It is not an instruction to treat older plans as current. Existing local changes were present during the audit; implementation work must preserve them and avoid reverting or overwriting them.

## Executive summary

BugLens already has one integrated FastAPI backend, React frontend, PostgreSQL retrieval store, an investigation/report pipeline, and Code Intelligence modules for localization, graph analysis, test execution, verification, patch proposals, review decisions, and draft PR preparation. The integration proposal should extend these systems rather than create another backend, retrieval engine, or UI.

The strongest architectural gaps for the proposed direction are:

1. There is no authenticated user or project authorization model. Investigations and retrieved evidence are not scoped to a project.
2. The main investigation lifecycle is a synchronous Python function scheduled with FastAPI `BackgroundTasks`; its state is persisted stage-by-stage, but it does not have durable graph checkpoints or resumable HITL pauses.
3. LangGraph is optional and only wraps the three-node localization flow in `ai/workflows/localization_agent.py`.
4. The shared report contract has structured retrieval and code evidence, but plan facts remain free-form strings. The patch-agent `ContextPack` is a `TypedDict`, not a versioned, validated, persisted evidence contract.
5. `/api/v1/metrics` returns aggregate BugLens investigation counts. Prometheus/Grafana instrumentation, a project-scoped metrics adapter, and a release-risk score are not implemented.
6. The existing review decision gates draft PR creation. It currently accepts a caller-supplied reviewer name and is not tied to an authenticated identity or project membership.

## Current implementation verified in code

| Area | Current state | Evidence in repository |
|---|---|---|
| Backend and frontend | Existing FastAPI app and React/Vite frontend; API routers are registered in one app | `backend/app/main.py`, `backend/app/api/v1/`, `frontend/src/` |
| Investigation lifecycle | Create record, then queue a seven-stage investigation through FastAPI `BackgroundTasks`; stage updates are persisted through the repository | `backend/app/api/v1/investigations.py`, `backend/app/services/investigation_service.py`, `backend/app/repositories/investigation_repository.py` |
| Retrieval | Existing hybrid search path is called by `evidence_service`; diagnostics are captured with results and failures are represented | `backend/app/services/evidence_service.py`, `retrieval/hybrid_search/` |
| Code Intelligence | Existing localization, graph building/Graphify adapter, graph persistence, impact analysis, test runner, sandbox policy, verification and patch-agent modules are present; their individual use must still be verified per execution path | `code_intelligence/`, `backend/app/services/investigation_service.py` |
| Verification and proposal | `/verify`, `/propose`, `/impact`, `/review`, and `/draft-pr` routes exist. Draft PR generation requires an approved stored review decision | `backend/app/api/v1/investigations.py`, `backend/app/services/investigation_service.py` |
| Human review | A review decision is persisted and used as a draft-PR gate. The reviewer identity is a request field; no authenticated identity or project-role check is visible | `shared/api_contracts/models.py`, `backend/app/services/investigation_service.py` |
| LangGraph | Optional `langgraph>=0.1` dependency; a three-node localization graph is compiled when available, with a direct fallback. The main lifecycle is not LangGraph-orchestrated | `pyproject.toml`, `ai/workflows/localization_agent.py`, `backend/app/services/investigation_service.py` |
| Context contract | Shared `HistoryMatch`, `CodeLocation`, `TestRun`, `RetrievalDiagnostics`, plan and report models exist. `facts` are `list[str]`; patch generation uses an unversioned `TypedDict` with selected evidence fields | `shared/api_contracts/models.py`, `code_intelligence/patch_agent/protocol.py` |
| Database | PostgreSQL schema and migrations 0001–0007 exist, including investigations, reports/evidence, review decisions, and code graph/sandbox-related tables. No users, sessions, projects, or project memberships were found in the inspected schema/migrations | `database/schema.sql`, `database/migrations/` |
| Metrics | Existing `/metrics` summarizes BugLens investigations and test outcomes; it does not query runtime resource metrics | `backend/app/api/v1/metrics.py`, `backend/app/services/metrics_service.py`, `shared/api_contracts/models.py` |
| Monitoring stack | Compose defines PostgreSQL, backend and frontend. No Prometheus, Grafana, Node Exporter, cAdvisor, or Prometheus instrumentation was found | `docker-compose.yml`, `docker-compose.prod.yml`, `pyproject.toml` |
| Release risk | No deterministic release-risk scoring module or score/report contract was found | `backend/app/`, `code_intelligence/`, `shared/api_contracts/models.py` |
| Frontend auth/projects | No login/current-user/project-membership route or protected-route flow was found. The settings page explicitly describes authentication as not implemented | `frontend/src/routes.tsx`, `frontend/src/pages/SettingsPage.tsx`, `backend/app/` |
| Test and CI setup | Backend, AI, retrieval, Code Intelligence and frontend tests exist. No `.github/workflows` CI workflow was found in the inspected inventory | `backend/tests/`, `ai/tests/`, `retrieval/tests/`, `code_intelligence/tests/`, `frontend/src/tests/` |

## Documents and claims that need reconciliation

- `docs/backend_code_intelligence_gap_plan.md` contains an older status table that says multiple Phase 2 modules are unwired. Current route and service code includes the Phase 2 endpoints and calls; verify each behavior against the relevant tests before relying on the old status.
- `docs/CONTEXT_PACK.md` contains older defect statements that conflict with the current verification and Phase 2 wiring visible in code.
- `docs/MASTER.md` contains both a broader LangGraph target and statements that the main pipeline remains straight-line Python/deferred. The code confirms the latter today.
- `BugLens_Complete_Project_Context.md` explicitly describes itself as a planning snapshot and must not be used as proof of current implementation.
- The supplied team prompt is a target specification. Its proposed module paths, table names, metrics, score weights, and graph nodes are examples until confirmed against existing interfaces and data.

## Architectural constraints for the integration

1. Keep the current backend, retrieval implementation, frontend, and Code Intelligence packages as the single product path.
2. Establish a project-scoped authorization interface before exposing investigation, evidence, repository, integration, monitoring, or risk data to multiple users.
3. Make evidence a typed, versioned contract. Every claim presented as a fact must resolve to a source identifier in that contract; hypotheses must remain labeled as hypotheses.
4. Keep orchestration, evidence assembly, integrations, risk calculation, and patch execution behind distinct module interfaces. LLM analysis must not execute PromQL or tests directly.
5. Persist human decisions with authenticated actor, scope, target action, decision, timestamp, and policy/version context. The graph checkpoint is workflow state, not the authorization record.
6. Treat absent, stale, or unavailable observations as unknown with coverage/limitations. Never convert missing metrics into zero risk or demo values into live data.
7. LangGraph checkpoint IDs must be generated and authorized by the backend. A client-provided `thread_id` must never grant access to a checkpoint.
8. Database changes must be additive migrations that work for existing volumes; compose initialization scripts alone are insufficient.
9. Any change to the existing dirty working tree must be scoped and reviewed. Do not reset, clean, or overwrite unrelated work.

## Version-sensitive documentation note

The current LangGraph documentation describes human pauses through `interrupt()` and resumption through a checkpointer plus a configured `thread_id`. Production use requires a durable checkpointer; an in-memory saver is suitable only for examples/tests. Before implementation, confirm the installed LangGraph/checkpointer package versions and the project's supported invocation API. The repository currently declares only the broad optional range `langgraph>=0.1`.

## Audit limits

This was a source/configuration audit, not a live deployment verification. PostgreSQL, Docker Compose, external Jira/Confluence/GitHub services, Graphify executable availability, and monitoring endpoints were not started or queried. The audit therefore does not claim that those runtime integrations are reachable or configured.
