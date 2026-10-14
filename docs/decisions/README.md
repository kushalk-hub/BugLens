# docs/decisions

Architecture Decision Records (ADRs). One short file per significant decision.

## Format

```
# ADR-000N: <title>
Status: Proposed | Accepted | Superseded by ADR-XXXX
Date: YYYY-MM-DD
Context: ...
Decision: ...
Consequences: ...
```

## Naming

`0001-modular-monolith.md`, `0002-single-root-pyproject.md`, ...

## Planned records

- **0001** — Modular monolith over microservices.
- **0002** — Single root `pyproject.toml` workspace (one install for all Python modules).
- **0003** — Synthetic historical data for the demo, clearly labelled.
- **0004** — Deterministic verdicts, separate from LLM output.
- **0005** — Local Docker as convenience isolation only (not a security boundary).
- **[0006](0006-demo-runtime.md)** — Demo runtime: SQLite + FTS5 + TF-IDF, heuristic planner,
  RCA + simulated Confluence (Accepted for the 4-day demo).
- **[0007](0007-embeddings-pgvector.md)** — Retrieval on PostgreSQL + pgvector + local
  sentence-transformers, hybrid search with RRF (Accepted; supersedes ADR-0006 for retrieval).

Create a new file when a decision affects more than one module or is hard to reverse.
