# BugLens System Architecture (Current)

## Overview
BugLens is a modular monolith for evidence-backed bug investigation. It uses a local GPT-2 model for labelled draft prose only; deterministic retrieval, code analysis, graph evidence, risk scoring, and verification remain authoritative.

- Frontend: React 18 + Vite + Tailwind (`frontend/`), Bauhaus light UI.
- Backend: FastAPI `/api/v1` (`backend/app/`).
- AI workflow: deterministic heuristic planner + LangGraph StateGraph orchestration (`ai/`).
- Local LLM: GPT-2 loaded from an existing local Hugging Face snapshot (`ai/llm/gpt2_local.py`, `backend/app/services/llm/gpt2_service.py`).
- Retrieval: hybrid search over Postgres/pgvector + FTS + trigram (`retrieval/`).
- Code intelligence: AST/Graphify graph, localization, patch proposal, test runner, integrity/verdict (`code_intelligence/`).
- DB: PostgreSQL + pgvector schema/migrations (`database/`).

## Main Investigation Flow
1. Client submits bug to `POST /api/v1/investigations`.
2. Backend creates investigation record and starts background execution.
3. Background execution:
   - retrieves historical evidence (`retrieval.hybrid_search.search`)
   - localizes code / graph evidence
   - runs deterministic planner (`ai.workflows.investigation_graph`)
   - runs LangGraph StateGraph workflow (`ai.workflows.langgraph_investigation.run_langgraph_investigation`)
   - optionally generates a labelled GPT-2 draft (`gpt2_draft_generation`) and validates it (`validate_draft_output`)
   - builds/persists context pack, report, and workflow trace sidecar (`.buglens/workflow/{id}.json`)
4. Client fetches status/report (`/investigations/{id}`, `/report`).

## LangGraph Workflow (actual execution)
`ai/workflows/langgraph_investigation.py` defines a real `StateGraph` with nodes:
- `understand_bug`
- `retrieve_history`
- `detect_duplicates`
- `localize_code`
- `analyze_observability`
- `generate_rca_fix`
- `gpt2_draft_generation` (local GPT-2; labelled draft only)
- `validate_draft_output` (deterministic guardrails)
- `build_report`

The compiled graph is invoked during investigation background execution (`backend/app/services/investigation_service.py`).

## GPT-2 Boundary (enforced)
- Provider: local GPT-2 only (`LLM_PROVIDER=local`, `GPT2_MODEL_PATH` points to existing snapshot).
- Used for: preliminary prose draft/summaries only.
- Not used for: duplicate similarity/scoring, evidence selection, classification, impact edges, risk score, verification verdict, or any fabricated record.
- Output is labelled via `gpt2_draft` (`status/model/provider/draft/disclaimer/latency_ms`) and validated before exposure.

## Duplicate Detection
- `POST /api/v1/duplicates/check` uses hybrid retrieval and returns explainable candidate reasons/likelihood.
- `POST/GET /api/v1/duplicates/decisions` stores human confirm/reject/related decisions.
- Similarity/scoring is deterministic retrieval logic (not GPT-2).

## Observability
- `GET /api/v1/observability/*` queries Prometheus/Loki when configured. Prometheus scrapes the API's HTTP counters/histograms; Grafana Alloy collects BugLens Compose service logs through a read-only Docker socket proxy and ships them to Loki.
- If not configured/unavailable, returns explicit `simulated`/`degraded` mode (never presented as live production telemetry).

## Release Risk
- `GET /api/v1/risk/*` computes transparent deterministic rule-based score (`deterministic_rule_based_v1`).

## Code Graph / Impact
- Graphify artifact metadata and report endpoints expose indexed graph data.
- Impact analysis (`/investigations/{id}/impact`) reads persisted `code_edges` and resolves a real indexed `graph_version`; response includes an explicit disclaimer when requested commit is unindexed.

## Fix Verification / Human Review
- `POST /investigations/{id}/propose` returns a candidate unified diff (heuristic/offline by default; no tests run by patch agent).
- `POST /investigations/{id}/verify` applies candidate patch to an isolated baseline overlay, runs actual pytest command, computes integrity, and returns deterministic verdict (`VERIFIED`/`NOT_VERIFIED`/`NEEDS_REVIEW`/`BLOCKED`).
- `POST /investigations/{id}/review` records human decision; no auto-merge.
- `POST /investigations/{id}/draft-pr` creates draft PR only when GitHub/branch prerequisites are satisfied; otherwise returns honest 503.

## CrashLab Validation
- CrashLab is a separate FastAPI app (`crashlab/app.py`, port 8099).
- `scripts/run_live_crashlab_validation.py` runs CrashLab and BugLens as separate processes and uses real HTTP to submit failures to BugLens.
