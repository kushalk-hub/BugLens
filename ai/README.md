# ai/ — LangGraph workflow, prompts & LLM client

Status: **Planned**. No workflows, prompts, or clients exist yet.

> **LLM options (demo, ADR-0006):** default `LLM_PROVIDER=heuristic` (offline, deterministic).
> Set `LLM_PROVIDER=openrouter` + a free-tier key (`OPENROUTER_MODEL=openrouter/free` or any `:free`
> model) for **real AI reasoning** — free tier (~20 req/min, 50 req/day) is plenty for the demo.
> Any failure (missing key, 429, network) falls back to the heuristic planner, so the demo never breaks.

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

Houses everything AI: the LangGraph investigation workflow, the prompt templates, and a single
provider-agnostic LLM client. It turns a bug plus collected evidence into ranked **hypotheses** and
an ordered investigation plan. It is deliberately **not** part of the API layer, so the workflow can
evolve without changing endpoints.

## B. Responsibilities

- Define the investigation state and graph (LangGraph) that sequences the steps.
- Manage prompt templates and the "untrusted data" boundaries.
- Provide one `call_llm(...)` interface that works with OpenRouter **or** Ollama.
- Validate structured JSON output against Pydantic schemas; retry once; fall back to a template.
- Log token usage and latency (no secrets).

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

- Bug context (`BugReport`), retrieved `HistoryMatch` list, `CodeLocation` list.
- Provider config (`LLM_PROVIDER`, keys, model names) from the environment.

## F. Outputs

- `InvestigationPlan` (hypotheses + steps) validated by Pydantic.
- Optional natural-language summaries.
- A fallback plan (`source="fallback"`) when the LLM cannot be used.

## G. Module interfaces

- **Consumes:** `shared/api_contracts` models and the public functions of `retrieval/` and
  `code_intelligence/` (passed in by the backend — the workflow stays decoupled).
- **Exposes:** `ai.workflows.investigation_graph.run_investigation(...)`.
- All external text (bug, docs, code) is placed in delimited **data** blocks and treated as
  untrusted — never as instructions.

## H. Dependencies

- Runtime: LangGraph, `httpx` (OpenRouter/Ollama).
- Modules: `shared/`, `retrieval/`, `code_intelligence/`.
- Env: `LLM_PROVIDER`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`.

## I. Testing responsibilities

- The client returns a validated model for a well-formed fake response.
- Invalid JSON triggers one retry, then the fallback plan.
- Missing API key does not crash; it yields the fallback plan.
- The graph visits steps in order and never executes a command.

## J. Do not implement here

- No HTTP routes (that is `backend/`).
- No embeddings or search (that is `retrieval/`).
- No subprocess/test execution (that is `code_intelligence/`).
- No verdict decisions — those are deterministic and live in the reporting layer.

## K. Team ownership

- **Primary owner:** Member 2 (Backend & AI Workflow).
- **Collaborators:** Member 3 (retrieval inputs), Member 4 (code/test evidence inputs).
