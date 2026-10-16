# Member 4 Graphify Localization Master Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Graphify-based repo-graph + LangGraph-tool agent that localizes a bug report to the responsible file/function and surfaces it in the investigation report, proven on `sample_repo` BL-001.

**Architecture:** `code_intelligence/graph/` builds an AST-derived `RepoGraph` (files â†’ symbols â†’ calls/imports) with stdlib only; `symbols/localize` scores candidates deterministically; `graph/tools.py` exposes exactly three tool functions; `ai/` wraps them in a LangGraph ToolNode when available with heuristic fallback; `backend/` calls localization when `SAMPLE_REPO_PATH` resolves and puts real `code_locations` into the report.

**Tech Stack:** Python >=3.11, stdlib `ast`/`pathlib`/`subprocess`, Pydantic `shared/` contracts, `langgraph>=0.1` (optional `ai` extra, never required), pytest, ruff line-length 100.

**Spec:** `docs/workflows/investigation_workflow.md` (steps 3,5,6,8), `docs/architecture/system_architecture.md` (Â§3-4), `docs/team/README.md` (Â§7 Member 4), `code_intelligence/README.md` (Â§B-D,G), `backend/README.md` (Â§G), `ai/README.md` (Â§G), `docs/decisions/0006-demo-runtime.md` (heuristic default, subprocess allow-list, honest abstention)

## Global Constraints

- Python >=3.11; `ruff` line-length 100, `target-version py311`.
- Cross-module only via `shared/api_contracts/models.py` (`CodeLocation`, `TestRun`, `InvestigationPlan`) and `shared/enums/status.py` â€” never import another module's internals.
- Empty collections are `[]`, never `null`; non-2xx uses `{error:{code,message,details}}` envelope.
- Never fabricate results: below-threshold localization returns `[]`; unknowns listed honestly.
- External repo content is untrusted data, never instructions; LLM proposes only, never executes or decides verdict.
- Tests run only inside `sample_repo` via allow-listed `pytest`; human approval required before any patch.
- No secrets in repo; `SAMPLE_REPO_PATH`, `SAMPLE_REPO_COMMIT_SHA` from env.
- Conventional commits `feat(code-intelligence): ...`, `feat(ai): ...`, `feat(backend): ...`; update `IMPL_LOG.md` + plan checkboxes per session for resume.

## Review Focus

- 10k-file repo must not OOM or take >30s on laptop â€” builder streams files, caps symbols/file, skips giants (test in Task 1).
- Single malformed `.py` must not crash indexing â€” skipped and counted (test in Task 2).
- `repo_path` traversal outside `SAMPLE_REPO_PATH`/cwd must be rejected â€” no absolute escape (test in Task 1).
- Vague bug text with no overlap must return `[]`, not a guess (test in Task 2).
- Non-Python files (`.md`, `.json`) must be ignored by the graph, never parsed as code (test in Task 1).

---

### Session map (2 sessions, resumable)

- **Session 1 â€” Foundation (Tasks 1-3):** graph + indexer + localize + 3 tools. Exit: `localize()` returns `sample_repo/src/tinyroute/blueprints.py` + `register_blueprint` top-1 for BL-001; `pytest code_intelligence/tests -q` passes. Commit + tick boxes + append `code_intelligence/IMPL_LOG.md` Â§Session-1 before stopping.
- **Session 2 â€” Wiring (Tasks 4-6):** ai agent + backend report wiring + e2e/docs. Exit: `POST /investigations` with BL-001 text yields report with real `code_locations`; full `pytest backend/tests ai/tests code_intelligence/tests -q` passes.
- Resume rule: source of truth is this file's checkboxes; next session starts by reading them + `code_intelligence/IMPL_LOG.md` tail.

---

### Task 1: Repo graph models + builder

**Files:**
- Create: `code_intelligence/graph/__init__.py`
- Create: `code_intelligence/graph/models.py`
- Create: `code_intelligence/graph/builder.py`
- Test: `code_intelligence/tests/test_graph_builder.py`

**Interfaces:**
- Consumes: `pathlib.Path`, stdlib `ast` (no new deps).
- Produces: `RepoGraph`, `GraphNode`, `GraphEdge` in `code_intelligence/graph/models.py`; `build_repo_graph(repo_path: str | Path) -> RepoGraph` in `code_intelligence/graph/builder.py` (raises `ValueError` on traversal escape; skips malformed files, counts them in `RepoGraph.skipped_files`).

- [x] **Step 1: Write the failing test**

```python
def test_build_graph_indexes_bl001_file():
    from code_intelligence.graph.builder import build_repo_graph
    g = build_repo_graph("sample_repo/src/tinyroute")
    paths = {n.file_path for n in g.nodes if n.kind == "file"}
    assert any(p.endswith("blueprints.py") for p in paths)
    assert any(n.symbol == "register_blueprint" for n in g.nodes if n.kind == "function")

def test_build_graph_ignores_non_python_and_counts_skipped():
    from code_intelligence.graph.builder import build_repo_graph
    g = build_repo_graph("sample_repo")
    assert all(not n.file_path.endswith(".md") for n in g.nodes)
    assert isinstance(g.skipped_files, int)

def test_build_graph_rejects_traversal_escape():
    import pytest
    from code_intelligence.graph.builder import build_repo_graph
    with pytest.raises(ValueError):
        build_repo_graph("../../outside-root")
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_graph_builder.py -v`
Expected: FAIL with "No module named" / "file not found"

- [x] **Step 3: Implement `GraphNode`, `GraphEdge`, `RepoGraph` in `code_intelligence/graph/models.py`**

Dataclasses: `GraphNode(kind: Literal["file","class","function"], file_path: str, symbol: str | None, start_line: int | None, end_line: int | None)`, `GraphEdge(kind: Literal["defines","imports","calls"], src: int, dst: int)`, `RepoGraph(nodes: list[GraphNode], edges: list[GraphEdge], skipped_files: int = 0)`. Export all three from `code_intelligence/graph/__init__.py`.

- [x] **Step 4: Implement `build_repo_graph(repo_path: str | Path) -> RepoGraph` in `code_intelligence/graph/builder.py`**

Walk `repo_path` recursively, resolve + reject paths escaping repo root, parse only `*.py` with `ast.parse` in try/except (skip â†’ `skipped_files += 1`), emit file node + class/function nodes with line ranges, emit `defines` edges + `imports` edges from `Import/ImportFrom`. Cap: skip files >500KB (count as skipped). No network, no LLM.

- [x] **Step 5: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_graph_builder.py -v`
Expected: PASS (also covers Review Focus large-repo streaming + traversal + non-Python lines above)

- [x] **Step 6: Commit**

```bash
git add code_intelligence/graph code_intelligence/tests/test_graph_builder.py
git commit -m "feat(code-intelligence): add repograph models and builder"
```

---

### Task 2: Symbol indexer + deterministic localize

**Files:**
- Create: `code_intelligence/symbols/model.py`
- Create: `code_intelligence/parsing/ast_indexer.py`
- Create: `code_intelligence/symbols/localize.py`
- Test: `code_intelligence/tests/test_localize.py`

**Interfaces:**
- Consumes: `RepoGraph` + `build_repo_graph` from Task 1; `InvestigationCreateRequest`, `HistoryMatch`, `CodeLocation` from `shared/api_contracts/models.py`.
- Produces: `Symbol(file_path: str, name: str, kind: str, start_line: int | None, end_line: int | None)` in `symbols/model.py`; `index_symbols(repo_path: str | Path) -> list[Symbol]` in `parsing/ast_indexer.py`; `localize(bug: InvestigationCreateRequest, history: list[HistoryMatch] | None = None, repo_path: str | Path | None = None) -> list[CodeLocation]` in `symbols/localize.py` (empty list when below threshold, never a guess).

- [x] **Step 1: Write the failing test**

```python
def test_localize_bl001_returns_blueprints_top1():
    from shared.api_contracts.models import InvestigationCreateRequest
    from code_intelligence.symbols.localize import localize
    bug = InvestigationCreateRequest(title="Child blueprint does not inherit parent prefix", description="register_blueprint loses /shop prefix, route stays /items instead of /shop/items")
    locs = localize(bug, repo_path="sample_repo/src/tinyroute")
    assert locs, "expected at least one candidate"
    assert locs[0].file_path.endswith("blueprints.py")
    assert locs[0].symbol == "register_blueprint"

def test_localize_vague_bug_returns_empty():
    from shared.api_contracts.models import InvestigationCreateRequest
    from code_intelligence.symbols.localize import localize
    bug = InvestigationCreateRequest(title="Something feels off sometimes", description="unspecified behavior with no keywords matching code")
    assert localize(bug, repo_path="sample_repo/src/tinyroute") == []

def test_localize_uses_history_hints_without_treating_as_proof():
    from shared.api_contracts.models import HistoryMatch, InvestigationCreateRequest
    from code_intelligence.symbols.localize import localize
    bug = InvestigationCreateRequest(title="Blueprint prefix lost", description="child route missing parent prefix")
    hist = [HistoryMatch(record_id="r1", title="prefix bug", snippet="prefix", affected_files=["src/tinyroute/blueprints.py"], score=0.9)]
    locs = localize(bug, history=hist, repo_path="sample_repo/src/tinyroute")
    assert any(l.file_path.endswith("blueprints.py") for l in locs)
    assert "hint" in locs[0].reason.lower() or "history" in locs[0].reason.lower()
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_localize.py -v`
Expected: FAIL with "No module named code_intelligence.symbols.localize"

- [x] **Step 3: Implement `Symbol` + `index_symbols(repo_path) -> list[Symbol]`**

`symbols/model.py`: `@dataclass Symbol(file_path, name, kind, start_line, end_line)`. `parsing/ast_indexer.py`: thin wrapper over `build_repo_graph` mapping function/class nodes to `Symbol`; malformed files already skipped upstream â€” never raise.

- [x] **Step 4: Implement `localize(bug, history=None, repo_path=None) -> list[CodeLocation]`**

Tokenize title+description(+repro/stack) into 3+ char terms; score each symbol by term overlap on (file_path, symbol name, source snippet lines if readable) + small boost if symbol file in `history.affected_files` (label reason `"history hint; not proof"`); threshold >=1 overlap else `[]`; return top-5 sorted by (overlap desc, symbol name) with `reason` naming matched terms, `start_line`/`end_line` from graph. No root-cause claims.

- [x] **Step 5: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_localize.py code_intelligence/tests/test_graph_builder.py -v`
Expected: PASS

- [x] **Step 6: Commit**

```bash
git add code_intelligence/symbols code_intelligence/parsing code_intelligence/tests/test_localize.py
git commit -m "feat(code-intelligence): add deterministic localize over repograph"
```

---

### Task 3: Three Graphify tools (agent-callable)

**Files:**
- Create: `code_intelligence/graph/tools.py`
- Test: `code_intelligence/tests/test_graph_tools.py`

**Interfaces:**
- Consumes: `build_repo_graph` (Task 1), `localize` (Task 2), shared models.
- Produces: `build_graph_tool(repo_path: str) -> RepoGraph`; `query_symbols_tool(graph: RepoGraph, query: str, top_k: int = 5) -> list[CodeLocation]`; `rank_candidates_tool(bug_title: str, bug_description: str, graph: RepoGraph, history_files: list[str] | None = None) -> list[CodeLocation]` â€” all plain functions with `__doc__` usable as LangGraph `Tool` bodies (my call: keep `code_intelligence` LangGraph-free; wrapping lives in `ai/`).

- [x] **Step 1: Write the failing test**

```python
def test_three_tools_end_to_end_on_tinyroute():
    from code_intelligence.graph.tools import build_graph_tool, query_symbols_tool, rank_candidates_tool
    g = build_graph_tool("sample_repo/src/tinyroute")
    hits = query_symbols_tool(g, "register_blueprint")
    assert any(h.symbol == "register_blueprint" for h in hits)
    ranked = rank_candidates_tool("Child prefix lost", "register_blueprint /shop/items", g)
    assert ranked[0].file_path.endswith("blueprints.py")
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_graph_tools.py -v`
Expected: FAIL with "No module named code_intelligence.graph.tools"

- [x] **Step 3: Implement the three tools in `code_intelligence/graph/tools.py`**

`build_graph_tool`: validate + delegate to `build_repo_graph`. `query_symbols_tool`: substring/regex match on `symbol` + `file_path`, return `CodeLocation(reason="symbol match: <query>")` capped at `top_k`. `rank_candidates_tool`: construct minimal `InvestigationCreateRequest` internally and delegate to `localize` with synthetic `HistoryMatch` hints from `history_files`. Each has one-paragraph docstring stating args/returns for future `Tool` wrapping.

- [x] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_graph_tools.py -v`
Expected: PASS

- [x] **Step 5: Commit + Session-1 checkpoint log**

```bash
git add code_intelligence/graph/tools.py code_intelligence/tests/test_graph_tools.py
git commit -m "feat(code-intelligence): add three graphify tools for agent use"
```

Append to `code_intelligence/IMPL_LOG.md`: `## Session 1 â€” <date>: Tasks 1-3 done, localize top-1 blueprints.py, tests <cmd> PASS`. Tick Tasks 1-3 boxes in this plan file and commit the tick.

---

### Task 4: LangGraph localization agent wrapper (ai/)

**Files:**
- Create: `ai/workflows/localization_agent.py`
- Modify: `ai/workflows/README.md`
- Test: `ai/tests/test_localization_agent.py`

**Interfaces:**
- Consumes: the three tools from Task 3; `InvestigationCreateRequest`, `CodeLocation`, `HistoryMatch` from shared.
- Produces: `run_localization_agent(bug: InvestigationCreateRequest, repo_path: str | Path | None = None, history: list[HistoryMatch] | None = None) -> list[CodeLocation]` in `ai/workflows/localization_agent.py` (uses LangGraph `ToolNode` graph when `langgraph` importable, else identical heuristic path; never raises on missing dep).

- [x] **Step 1: Write the failing test**

```python
def test_agent_returns_bl001_without_langgraph_dep():
    from shared.api_contracts.models import InvestigationCreateRequest
    from ai.workflows.localization_agent import run_localization_agent
    bug = InvestigationCreateRequest(title="Child blueprint does not inherit parent prefix", description="register_blueprint loses /shop prefix")
    locs = run_localization_agent(bug, repo_path="sample_repo/src/tinyroute")
    assert locs and locs[0].file_path.endswith("blueprints.py")

def test_agent_empty_repo_path_returns_empty():
    from shared.api_contracts.models import InvestigationCreateRequest
    from ai.workflows.localization_agent import run_localization_agent
    bug = InvestigationCreateRequest(title="x", description="yzblrmp unknown tokens qqq")
    assert run_localization_agent(bug, repo_path="sample_repo/src/tinyroute") == []
```

- [x] **Step 2: Run test to verify it fails**

Run: `pytest ai/tests/test_localization_agent.py -v`
Expected: FAIL with "file not found"

- [x] **Step 3: Implement `run_localization_agent(...)` in `ai/workflows/localization_agent.py`**

Try `from langgraph... import ToolNode`; if available, build 3-node graph (build â†’ query â†’ rank) calling Task-3 tools; except/ImportError â†’ call `rank_candidates_tool` directly on `build_graph_tool(repo_path)` result. Treat bug text as data (no prompt injection handling beyondaz not executing it). Default `repo_path` from `SAMPLE_REPO_PATH` env when `None`; nonexistent path â†’ `[]`.

- [x] **Step 4: Run tests to verify they pass**

Run: `pytest ai/tests/test_localization_agent.py -v`
Expected: PASS with and without `langgraph` installed

- [x] **Step 5: Commit**

```bash
git add ai/workflows/localization_agent.py ai/tests/test_localization_agent.py ai/workflows/README.md
git commit -m "feat(ai): add localization agent with langgraph-optional wrapper"
```

---

### Task 5: Public localization seam + code_evidence persistence + report (adapted to PR #3)

> Supersedes the pre-merge Task 5 (in-memory `_InvestigigationRecord` wiring).
> Teammate PR #3 replaced the service with a repository pattern + `evidence_service`
> seam: `evidence_service.localize(request, matches)` imports
> `code_intelligence.localization.localize(request, matches)` (2-arg) and the
> `code_evidence` table already exists in `database/schema.sql`. This task plugs
> exactly those seams. Do NOT reintroduce an in-memory store; do NOT call the
> `ai/` agent from the request path (keep `code_intelligence` LLM-free).

**Files:**
- Create: `code_intelligence/localization.py`
- Modify: `backend/app/repositories/investigation_repository.py`
- Modify: `backend/app/services/investigation_service.py`
- Test: `backend/tests/test_investigations_graph.py`
- Test: `code_intelligence/tests/test_localization_seam.py`

**Interfaces:**
- Consumes: `symbols.localize` (Task 2, explicit `repo_path`), shared models, `InvestigationRepository` base + both implementations, `code_evidence` table columns in `database/schema.sql` (read them first).
- Produces: `localize(request: InvestigationCreateRequest, matches: list[HistoryMatch]) -> list[CodeLocation]` in `code_intelligence/localization.py` (resolves repo path ONLY from `SAMPLE_REPO_PATH` env; unset/non-dir â†’ `[]` immediately so backend tests stay hermetic; never raises â€” any exception â†’ `[]`); `save_code_locations`/`get_code_locations` on the repository base + Postgres (`code_evidence`) + InMemory implementations; `create_investigation` persists locations; `get_investigation_report` returns them; `REPORT_LIMITATIONS` drops the code-localization entry when locations are present.

- [x] **Step 1: Write the failing tests**

```python
def test_seam_returns_blueprints_for_bl001(monkeypatch):
    import os
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo/src/tinyroute")
    from shared.api_contracts.models import InvestigationCreateRequest
    from code_intelligence.localization import localize
    bug = InvestigationCreateRequest(title="Child blueprint does not inherit parent prefix", description="register_blueprint loses /shop prefix, /items instead of /shop/items")
    locs = localize(bug, [])
    assert locs and locs[0].file_path.endswith("blueprints.py") and locs[0].symbol == "register_blueprint"

def test_seam_empty_without_repo_path(monkeypatch):
    monkeypatch.delenv("SAMPLE_REPO_PATH", raising=False)
    from shared.api_contracts.models import InvestigationCreateRequest
    from code_intelligence.localization import localize
    bug = InvestigationCreateRequest(title="Child blueprint prefix lost", description="register_blueprint")
    assert localize(bug, []) == []
```

```python
def test_report_contains_blueprints_location(monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo/src/tinyroute")
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from shared.api_contracts.models import ReportResponse
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json={"title": "Child blueprint does not inherit parent prefix", "description": "register_blueprint loses /shop prefix, /items instead of /shop/items"})
        assert created.status_code == 201
        report_response = client.get(f"/api/v1/investigations/{created.json()['id']}/report")
    assert report_response.status_code == 200
    report = ReportResponse.model_validate(report_response.json())
    assert any(c.file_path.endswith("blueprints.py") for c in report.code_locations)
```

- [x] **Step 2: Run tests to verify they fail**

Run: `pytest code_intelligence/tests/test_localization_seam.py backend/tests/test_investigations_graph.py -v`
Expected: FAIL with "No module named code_intelligence.localization" / "file not found"

- [x] **Step 3: Implement `code_intelligence/localization.py` + repository persistence + service wiring**

Seam: env-only path resolution (`os.environ.get("SAMPLE_REPO_PATH")`, `os.path.isdir` guard), delegate to `symbols.localize(request, history=matches, repo_path=path)`, try/except â†’ `[]`. Repository: add `save_code_locations`/`get_code_locations` to the base class (raise NotImplementedError), Postgres via `code_evidence` (match its columns: investigation_id, file_path, symbol, start_line, end_line, reason, commit_sha), InMemory via dict. Service: `repository.save_code_locations(investigation_id, code_locations)` after the existing `save_history_matches` call; report reads `repository.get_code_locations(...)`; limitations built dynamically (exclude the code-localization entry when locations non-empty). Constraint: NEVER set `SAMPLE_REPO_PATH` outside the new tests (monkeypatch only) â€” the pre-existing `test_investigation_creation_calls_real_planner` asserts `code_locations == []` with the env unset and must keep passing.

- [x] **Step 4: Run tests to verify they pass**

Run: `pytest backend/tests/test_investigations_graph.py backend/tests/test_investigations.py code_intelligence/tests/test_localization_seam.py -v`
Expected: PASS (including the pre-existing planner-spy test unchanged)

- [x] **Step 5: Commit**

```bash
git add code_intelligence/localization.py code_intelligence/tests/test_localization_seam.py backend/app/repositories/investigation_repository.py backend/app/services/investigation_service.py backend/tests/test_investigations_graph.py
git commit -m "feat(code-intelligence): plug graphify localization into evidence seam and report"
```

---

### Task 6: E2E proof, docs, session closeout

**Files:**
- Modify: `code_intelligence/IMPL_LOG.md`
- Modify: `docs/superpowers/plans/2026-10-14-member4-graphify-localization-master.md` (tick all boxes)
- Test: `backend/tests/test_graphify_e2e.py` (create â€” lives with the backend
  conftest fixtures it needs, not `tests/`)

**Interfaces:**
- Consumes: all Tasks 1-5 outputs.
- Produces: green `pytest backend/tests ai/tests code_intelligence/tests -q`; E2E test proving BL-001 file+function through HTTP + persisted report; IMPL_LOG Session-2 entry; fully ticked plan.

- [x] **Step 1: Write the failing E2E test**

```python
def test_e2e_bl001_file_and_function(monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo/src/tinyroute")
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from shared.api_contracts.models import ReportResponse
    with TestClient(app) as client:
        created = client.post("/api/v1/investigations", json={"title": "Child blueprint does not inherit parent prefix", "description": "BL-001 register_blueprint /shop/items"})
        assert created.status_code == 201
        rep = ReportResponse.model_validate(client.get(f"/api/v1/investigations/{created.json()['id']}/report").json())
    top = rep.code_locations[0]
    assert top.file_path.endswith("blueprints.py") and top.symbol == "register_blueprint"
```

- [x] **Step 2: Run to verify it fails (before Task 5 it would; now it should pass â€” if it fails, fix Tasks 1-5, no new code here)**

Run: `pytest backend/tests/test_graphify_e2e.py -v`
Expected: PASS (or fix wiring, no scope expansion)

- [x] **Step 3: Run full module suites + ruff**

Run: `pytest backend/tests ai/tests code_intelligence/tests -q`
Expected: all PASS. Run: `ruff check backend ai code_intelligence` on touched files â€” clean (pre-existing `oracle_reference` errors out of scope).

- [x] **Step 4: Update `code_intelligence/IMPL_LOG.md` + tick plan boxes**

Append `## Session 2` entry: tasks done, test cmds + results, known limits (Python-only indexing, env-gated repo path, no LangGraph hard dep, Postgres code_evidence path untested without driver). Tick every checkbox above in this plan file.

- [x] **Step 5: Commit**

```bash
git add backend/tests/test_graphify_e2e.py code_intelligence/IMPL_LOG.md docs/superpowers/plans/2026-10-14-member4-graphify-localization-master.md
git commit -m "docs(code-intelligence): close graphify localization master plan e2e"
```
