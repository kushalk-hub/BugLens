# docs/workflows

Documents the end-to-end investigation workflow and its step states.

## Contents

| File | What it is |
|---|---|
| [investigation_workflow.md](investigation_workflow.md) | The workflow, step sequence, states, and the three supported scenarios |

Related: [architecture diagrams](../architecture/README.md), [API contracts](../api/API_CONTRACTS.md).

## Step states

`PENDING → RUNNING → DONE`, with `FAILED` and `SKIPPED` as terminal alternatives per step. The
overall investigation uses `PENDING / RUNNING / COMPLETED / BLOCKED / FAILED / NEEDS_REVIEW`
(see `shared/enums/status.py`).
