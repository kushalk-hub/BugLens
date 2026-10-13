# ai/workflows

The deterministic, offline investigation planner.

`investigation_graph.py` exposes:

```python
run_investigation(
    bug: InvestigationCreateRequest,
    history_matches: list[HistoryMatch] | None = None,
    code_locations: list[CodeLocation] | None = None,
) -> InvestigationPlan
```

The planner uses simple evidence relevance heuristics, labels facts by provenance, keeps
hypotheses separate from unknowns, and returns ordered steps marked `PENDING`. It neither
retrieves evidence nor executes code or tests.

Owner: Member 2.
