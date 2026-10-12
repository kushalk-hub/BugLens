# docs/architecture

System architecture and module boundaries. The diagrams are the target design; features remain
**Planned** unless a doc says otherwise.

## Contents

| File | What it shows |
|---|---|
| [system_architecture.md](system_architecture.md) | Full narrative + all diagrams embedded |
| [system_architecture.mmd](system_architecture.mmd) | High-level system architecture |
| [component_interactions.mmd](component_interactions.mmd) | Modules and the contracts between them |
| [investigation_sequence.mmd](investigation_sequence.mmd) | The investigation sequence |
| [data_flow.mmd](data_flow.mmd) | Data flow from raw bug to report |
| [database_er.mmd](database_er.mmd) | Database ER diagram |

## The end-to-end workflow

1. A user submits a bug through the frontend.
2. The frontend sends a request to FastAPI.
3. The backend coordinates historical retrieval and repository analysis.
4. Retrieval returns relevant historical evidence.
5. Code intelligence returns relevant code and test evidence.
6. The AI workflow produces investigation hypotheses and next steps.
7. Approved tests are executed and actual results are collected.
8. The backend assembles the investigation report.
9. The frontend displays the results for human review.

## Responsibility boundaries

| Module | Owns | Must not do |
|---|---|---|
| `frontend/` | UI, API client, TS types | DB access, external APIs, business rules |
| `backend/` | HTTP API, validation, coordination, error handling | embeddings/search internals, code parsing, prompt text |
| `ai/` | LangGraph workflow, prompts, LLM client | HTTP routes, subprocess execution, verdict decisions |
| `retrieval/` | DB + embeddings + hybrid search + integrations + webhooks | report rendering, code parsing, LLM planning |
| `code_intelligence/` | repo analysis, parsing, localisation, test execution, evidence | search, LLM prompts, verdict decisions |
| `shared/` | contracts, enums, errors | any logic |

## Conceptual interfaces (documentation only)

These describe how modules talk, not their implementation:

- **Historical Retrieval** — in: bug description (+ optional repo context) → out: ranked historical
  records with source references.
- **Code Intelligence** — in: repository location + bug context → out: relevant files, functions,
  and test evidence.
- **AI Investigation** — in: bug context + historical evidence + code evidence → out: hypotheses and
  structured next steps.
- **Test Runner** — in: approved repository + permitted command → out: results, exit code, logs,
  execution metadata.
- **Report Generation** — in: investigation findings + test evidence → out: a structured report.

All cross-module data uses models from [shared/api_contracts/](../../shared/api_contracts/).
