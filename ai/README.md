# ai/ — LangGraph workflow, prompts & LLM client

Status: **Offline MVP implemented**. `workflows/investigation_graph.py` provides a deterministic,
network-free planner using the shared request, evidence, and `InvestigationPlan` models.

The current MVP does not use LangGraph, an LLM provider, credentials, or network access.
Provider-backed planning remains outside this implementation.

## Project workstreams (demo scope)

The demo is split into four workstreams; this folder is the primary home for the one(s) marked for
Member 2. Single source of truth: [`../docs/team/README.md`](../docs/team/README.md).

| # | Workstream | Lead | Co-lead / support | Primary folders |
|---|---|---|---|---|
| 1 | **Core Architecture** — end-to-end workflow design with FastAPI + React | Member 2 (API) | Member 1 (UI) | `backend/`, `frontend/` |
| 2 | **Data & Retrieval Setup** — PostgreSQL + pgvector and hybrid search approach | Member 3 | Member 2 | `database/`, `retrieval/` |
| 3 | **Basic Investigation Workflow** — analyse bug reports and identify relevant code files | Member 4 | Member 2 | `code_intelligence/`, `ai/` |
| 4 | **Evidence-Based Report** — investigation summaries with code context and findings | Member 2 (assembly) | Member 1 (UI), Member 4 (evidence) | `ai/`, `backend/`, `frontend/` |

**Your focus (Member 2, `ai/` half):** the **planning/graph logic behind Workstream 3** (hypotheses +
ordered steps) and the **summary generation for Workstream 4**. The deterministic parts of those
workstreams are owned by Member 4; here you own the AI-assisted parts and the fallback.

## A. Purpose

The current demo implementation turns a validated bug report and any supplied evidence into a
deterministic plan. It is deliberately not part of the API layer. LangGraph orchestration, prompts,
and provider-backed reasoning are future work and are not required by this offline MVP.

## B. Responsibilities

- Rank evidence-related hypotheses with deterministic, explainable relevance heuristics.
- Keep user-reported facts, supplied evidence, hypotheses, and unknowns distinct.
- Return the shared Pydantic `InvestigationPlan` without retrieving evidence or executing code.
- Treat any future provider-backed reasoning as untrusted and validate it against shared models.

## C. Folder-by-folder explanation

| Folder | What belongs here |
|---|---|
| `workflows/` | LangGraph state, nodes, and the compiled investigation graph. |
| `prompts/` | Prompt templates (planning, summarisation) as text files or Python constants. |
| `llm/` | The provider-agnostic client: `call_llm`, provider adapters, JSON validation/fallback. |
| `tests/` | Workflow and client tests using a fake LLM. |

## D. Files to create

| Suggested file | Contains |
|---|---|
| `workflows/state.py` | The workflow state object (bug, history, locations, plan, test run). |
| `workflows/investigation_graph.py` | Nodes + edges; `run_investigation(...)`. |
| `workflows/nodes.py` | Individual node functions (retrieve, localize, plan, test, verify). |
| `prompts/planner_prompt.py` | The structured-output planning prompt. |
| `prompts/summariser_prompt.py` | Optional report summariser prompt. |
| `llm/client.py` | `call_llm(prompt, schema) -> BaseModel`; provider switch. |
| `llm/providers.py` | OpenRouter and Ollama adapters. |
| `llm/fallback.py` | Deterministic template plan when the LLM is unavailable. |
| `tests/test_client.py`, `tests/test_graph.py` | Tests with a fake LLM. |

## E. Inputs

- `InvestigationCreateRequest`, optional `HistoryMatch` list, and optional `CodeLocation` list.

## F. Outputs

- `InvestigationPlan` with evidence-labeled facts, ranked hypotheses, ordered pending steps,
  unknowns, and a source label.
- Optional natural-language summaries.
- A fallback plan (`source="fallback"`) when the LLM cannot be used.

## G. Module interfaces

- **Consumes:** `InvestigationCreateRequest`, optional `HistoryMatch` and `CodeLocation` values,
  and `InvestigationPlan` from `shared/api_contracts`.
- **Exposes:** `run_investigation(bug, history_matches=None, code_locations=None) ->
  InvestigationPlan` from `ai.workflows.investigation_graph`.
- All external text (bug, docs, code) is placed in delimited **data** blocks and treated as
  untrusted — never as instructions.

## H. Dependencies

- Runtime: Python standard library and Pydantic models from `shared/`; no new dependency.
- Modules: `shared/`; evidence is passed in by the caller.
- Env: none for the offline planner.

## I. Testing responsibilities

- Tests cover supplied and missing evidence, output validation, pending step order, and
  non-fabrication. The planner does not execute commands.

## J. Do not implement here

- No HTTP routes (that is `backend/`).
- No embeddings or search (that is `retrieval/`).
- No subprocess/test execution (that is `code_intelligence/`).
- No verdict decisions — those are deterministic and live in the reporting layer.

## K. Team ownership

- **Primary owner:** Member 2 (Backend & AI Workflow).
- **Collaborators:** Member 3 (retrieval inputs), Member 4 (code/test evidence inputs).
