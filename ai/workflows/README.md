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

`localization_agent.py` exposes:

```python
run_localization_agent(
    bug: InvestigationCreateRequest,
    repo_path: str | Path | None = None,
    history: list[HistoryMatch] | None = None,
) -> list[CodeLocation]
```

It chains the `code_intelligence/graph` tools (`build_graph_tool` → `query_symbols_tool`
→ `rank_candidates_tool`) as a compiled three-node LangGraph `StateGraph` when `langgraph`
is importable, else the identical heuristic path calling the same tools directly. A missing
`langgraph` dependency never raises (`langgraph>=0.1` stays an optional `ai` extra).
`repo_path` defaults to the `SAMPLE_REPO_PATH` env var; a nonexistent path returns `[]`.
Bug text is treated as untrusted data (matched as text, never executed).

Owner: Member 2.
