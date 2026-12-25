# BugLens System Architecture (Current)

## Overview
BugLens is a modular monolith for evidence-backed bug investigation.

- Frontend: React + Vite (`frontend/`)
- Backend: FastAPI `/api/v1` (`backend/app/`)
- AI workflow: heuristic planner + LangGraph StateGraph orchestration (`ai/`)
- Retrieval: hybrid search over Postgres/pgvector + FTS + trigram (`retrieval/`)
- Code intelligence: AST graph/localization/verification/test runner (`code_intelligence/`)
- DB: PostgreSQL schema/migrations (`database/`)

## Main Investigation Flow
1. Client submits bug to `POST /api/v1/investigations`.
2. Backend creates investigation record and starts background execution.
3. Background execution:
   - retrieves historical evidence (`retrieval.hybrid_search.search`)
   - localizes code (legacy sample repo mapping)
   - runs heuristic/LLM planner (`ai.workflows.investigation_graph`)
   - runs LangGraph StateGraph workflow (`ai.workflows.langgraph_investigation.run_langgraph_investigation`) for node-traced analysis stages
   - generates graphify artifact (when configured)
   - prepares/stores test runs and context pack
4. Client fetches status/report (`/investigations/{id}`, `/report`).

## LangGraph Workflow (actual execution)
`ai/workflows/langgraph_investigation.py` defines a real `StateGraph` with nodes:
- understand_bug
- retrieve_history
- detect_duplicates
- localize_code
- analyze_observability
- generate_rca_fix
- build_report

The compiled graph is invoked during investigation background execution (`investigation_service.run_investigation_background`).

## Duplicate Detection
- `POST /api/v1/duplicates/check` uses hybrid retrieval and returns explainable candidate reasons/likelihood.
- `POST/GET /api/v1/duplicates/decisions` stores human confirm/reject/related decisions (file-backed `.buglens/duplicate_reviews.json`).

## Observability
- `GET /api/v1/observability/*` queries Prometheus/Loki when configured.
- If not configured/unavailable, returns explicit `simulated`/`degraded` mode (never presented as live production telemetry).

## Release Risk
- `GET /api/v1/risk/*` computes transparent deterministic rule-based score from investigation status/verification/test outcomes/limitations.

## CrashLab Validation
- CrashLab is a separate FastAPI app (`crashlab/app.py`, port 8099).
- `scripts/run_live_crashlab_validation.py` starts CrashLab and BugLens as separate processes and uses real HTTP to submit failures to BugLens.
