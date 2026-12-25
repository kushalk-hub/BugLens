# docs/ — Documentation index

All BugLens documentation lives here. Use this page as the entry point.

## Sections

| Folder | What it contains | Start here |
|---|---|---|
| [architecture/](architecture/README.md) | System design, module boundaries, diagrams | `architecture/system_architecture.md` |
| [api/](api/README.md) | API endpoints and shared-contract rules | `api/API_CONTRACTS.md` |
| [database/](database/README.md) | Data model, migrations, coordination | `database/DATABASE_DESIGN.md` |
| [workflows/](workflows/README.md) | The end-to-end investigation workflow | `workflows/investigation_workflow.md` |
| [team/](team/README.md) | Roles, ownership, workflow | `team/README.md` (single responsibilities file) |
| [decisions/](decisions/README.md) | Architecture decision records (ADRs) | `decisions/README.md` |

## Conventions

- Every doc states a **status**: Planned · Scaffolded · In Progress · Implemented.
- Prefer concrete BugLens examples over abstract wording.
- Keep links pointing to files that exist.
- When behaviour changes, update the matching doc in the same pull request.

## Reading order for a new teammate

1. [Verified context pack](CONTEXT_PACK.md) — what exists today, and which docs are stale
2. [Root README](../README.md)
3. [Team responsibilities](team/README.md) and [team workflow](team/TEAM_WORKFLOW.md)
4. [Architecture](architecture/README.md)
5. [Investigation workflow](workflows/investigation_workflow.md)
6. [API contracts](api/API_CONTRACTS.md) and [database design](database/DATABASE_DESIGN.md)
7. Your module README: `frontend/`, `backend/`, `ai/`, `retrieval/`, `code_intelligence/`, `shared/`, `database/`.
