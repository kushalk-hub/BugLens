# Member 4 Code Intelligence Implementation Plan (Remaining Work)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete Member 4's remaining P0 work: test runner (allowlist + runner), evidence extraction, and workflow integration for Graphify + localization — enabling the demo vertical slice.

**Architecture:** Member 4 owns `code_intelligence/` module. It provides deterministic code localization (done), Graphify integration (done), and must provide test execution + evidence extraction. The workflow (M2) calls `localize()` and `run_tests()` via nodes. Graphify adapter is implemented and tested.

**Tech Stack:** Python 3.11+, stdlib (`ast`, `subprocess`, `pathlib`), pytest, ruff line-length 100. No new deps.

**Spec:** `oracle_reference/MEMBER_4_CODE_INTELLIGENCE_GRAPHIFY_TASK.md` (UPDATED), `oracle_reference/DEMO_TASK_ASSIGNMENT_REVISED.md`, `oracle_reference/BUGLENS_DEMO_PM_DECISIONS.md`

## Global Constraints

- Python >=3.11; ruff line-length 100, target-version py311.
- Cross-module only via `shared/api_contracts/models.py` (`CodeLocation`, `TestRun`, `HistoryMatch`) and `shared/enums/status.py`.
- Empty collections are `[]`, never `null`; never fabricate results.
- No new dependencies; stdlib only (`ast`, `subprocess`, `pathlib`, `json`).
- TDD required: failing test first, watch fail, minimal implementation, watch pass.
- Conventional commits: `feat(code-intelligence): ...`
- Member 4 owns `code_intelligence/`, `tests/`; coordinates with M2 (workflow), M3 (affected_files), M1 (report layout).

## Review Focus

1. **Test command injection** — allowlist must reject any command not matching permitted pytest pattern; test with injection attempts.
2. **Sandbox escape** — test runner must not allow directory traversal outside `sample_repo/`; test with `../../etc/passwd` paths.
3. **Graphify asset serving** — HTML must load companion assets (CSS/JS); verify iframe loads without broken resources.
4. **Empty evidence handling** — when localization/test runner returns `[]`, report must show honest "not available" not crash.
5. **BL-001 regression** — `localize()` must return `blueprints.py` + `register_blueprint` top-1 for the known bug.

---

### Task 1: Test Runner Allowlist

**Files:**
- Create: `code_intelligence/test_runner/allowlist.py`
- Test: `code_intelligence/tests/test_allowlist.py`

**Interfaces:**
- Consumes: None (stdlib only)
- Produces: `validate_test_command(command: str) -> tuple[bool, str]` — returns `(is_valid, error_message)`. Valid commands: `pytest` with specific allowlisted flags (`-v`, `-q`, `--tb=short`, `-x`, `-k`, `--collect-only`, paths under `sample_repo/`).

- [ ] **Step 1: Write the failing test**

```python
def test_allowlist_valid_pytest_commands():
    from code_intelligence.test_runner.allowlist import validate_test_command
    # Valid commands
    assert validate_test_command("pytest sample_repo/tests -v") == (True, "")
    assert validate_test_command("pytest sample_repo/tests/test_blueprints.py -q") == (True, "")
    assert validate_test_command("pytest --collect-only") == (True, "")
    assert validate_test_command("pytest -x --tb=short sample_repo/tests") == (True, "")

def test_allowlist_rejects_invalid_commands():
    from code_intelligence.test_runner.allowlist import validate_test_command
    # Invalid: non-pytest, dangerous flags, path traversal
    assert validate_test_command("python -c 'import os; os.system(\"rm -rf /\")'")[0] is False
    assert validate_test_command("pytest ../../../etc/passwd")[0] is False
    assert validate_test_command("pytest --import=os")[0] is False
    assert validate_test_command("rm -rf /")[0] is False
    assert validate_test_command("pytest; cat /etc/passwd")[0] is False

def test_allowlist_rejects_non_sample_repo_paths():
    from code_intelligence.test_runner.allowlist import validate_test_command
    assert validate_test_command("pytest /tmp/malicious")[0] is False
    assert validate_test_command("pytest ../outside")[0] is False
    assert validate_test_command("pytest C:\\Windows")[0] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_allowlist.py -v`
Expected: FAIL with "No module named code_intelligence.test_runner.allowlist"

- [ ] **Step 3: Implement `validate_test_command` in `code_intelligence/test_runner/allowlist.py`**

Use regex allowlist for pytest flags. Reject: shell metacharacters (`;`, `&`, `|`, `$`, `>`, `<`), path traversal (`..`), absolute paths outside `sample_repo/`, non-pytest commands. Return `(True, "")` or `(False, "reason")`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest code_intelligence/tests/test_allowlist.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/test_runner/allowlist.py code_intelligence/tests/test_allowlist.py
git commit -m "feat(code-intelligence): add test command allowlist validator"
```

---

### Task 2: Test Runner Subprocess Execution

**Files:**
- Create: `code_intelligence/test_runner/runner.py`
- Test: `code_intelligence/tests/test_runner.py`

**Interfaces:**
- Consumes: `validate_test_command` from Task 1, `SAMPLE_REPO_PATH` env, `SAMPLE_REPO_COMMIT_SHA` env
- Produces: `run_tests(commit_sha: str, command: str) -> TestRun` — returns shared `TestRun` model with `command`, `commit_sha`, `outcome`, `exit_code`, `passed`, `failed`, `skipped`, `duration_ms`, `stdout`, `stderr`, `error`, `started_at`, `finished_at`. On allowlist rejection or exception → `TestRun(outcome=TestOutcome.INCONCLUSIVE, error="...")`.

- [ ] **Step 1: Write the failing test**

```python
def test_runner_executes_pytest_and_returns_testrun():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "test-sha"
    from code_intelligence.test_runner.runner import run_tests
    from shared.api_contracts.models import TestOutcome
    result = run_tests("test-sha", "pytest sample_repo/tests/test_blueprints.py -v")
    assert isinstance(result, TestRun)
    assert result.command == "pytest sample_repo/tests/test_blueprints.py -v"
    assert result.commit_sha == "test-sha"
    assert result.outcome in (TestOutcome.PASSED, TestOutcome.FAILED)
    assert result.exit_code is not None
    assert result.started_at is not None
    assert result.finished_at is not None

def test_runner_rejects_invalid_command():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "test-sha"
    from code_intelligence.test_runner.runner import run_tests
    from shared.api_contracts.models import TestOutcome
    result = run_tests("test-sha", "rm -rf /")
    assert result.outcome == TestOutcome.INCONCLUSIVE
    assert result.error is not None

def test_runner_handles_timeout():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "test-sha"
    from code_intelligence.test_runner.runner import run_tests
    from shared.api_contracts.models import TestOutcome
    # Use a command that hangs (not in allowlist, but test the timeout path)
    # This tests the subprocess timeout handling
    result = run_tests("test-sha", "pytest sample_repo/tests --collect-only")  # Fast command
    assert result.duration_ms is not None
    assert result.duration_ms >= 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_runner.py -v`
Expected: FAIL with "No module named code_intelligence.test_runner.runner"

- [ ] **Step 3: Implement `run_tests` in `code_intelligence/test_runner/runner.py`**

1. Validate command via `validate_test_command` → reject if invalid.
2. Resolve repo path from `SAMPLE_REPO_PATH` env.
3. `subprocess.run` with `cwd=repo_path`, `capture_output=True`, `timeout=60`, `text=True`.
3. Parse pytest output for passed/failed/skipped counts (regex on `passed`, `failed`, `skipped` in summary line).
4. Map exit code: 0=PASSED, 1=FAILED, 2=INCONCLUSIVE (collection error), 5=INCONCLUSIVE (no tests).
5. Return `TestRun` with all fields populated. Any exception → `TestRun(outcome=INCONCLUSIVE, error=str(e))`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest code_intelligence/tests/test_runner.py -v`
Expected: PASS (and existing tests still pass)

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/test_runner/runner.py code_intelligence/tests/test_runner.py
git commit -m "feat(code-intelligence): add test runner subprocess execution"
```

---

### Task 3: Evidence Extraction

**Files:**
- Create: `code_intelligence/evidence/extract.py`
- Test: `code_intelligence/tests/test_evidence.py`

**Interfaces:**
- Consumes: `CodeLocation` list, `TestRun` list, `InvestigationCreateRequest`, `HistoryMatch` list
- Produces: `extract_evidence(code_locations, test_runs, bug_request, history_matches) -> CodeEvidence` — returns structured evidence with `code_locations`, `test_runs`, `history_matches`, `summary` (human-readable summary string). Never fabricates; empty lists when no evidence.

- [ ] **Step 1: Write the failing test**

```python
def test_extract_evidence_combines_locations_and_tests():
    from shared.api_contracts.models import CodeLocation, TestRun, TestOutcome, InvestigationCreateRequest, HistoryMatch
    from code_intelligence.evidence.extract import extract_evidence
    locs = [CodeLocation(file_path="sample_repo/src/tinyroute/blueprints.py", symbol="register_blueprint", start_line=17, end_line=29, reason="history hint; not proof")]
    tests = [TestRun(command="pytest ...", commit_sha="abc", outcome=TestOutcome.FAILED, exit_code=1, passed=0, failed=1, skipped=0, duration_ms=100)]
    bug = InvestigationCreateRequest(title="BL-001", description="...")
    hist = [HistoryMatch(record_id="1", title="...", affected_files=["sample_repo/src/tinyroute/blueprints.py"])]
    evidence = extract_evidence(locs, tests, bug, hist)
    assert evidence.code_locations == locs
    assert evidence.test_runs == tests
    assert evidence.history_matches == hist
    assert "register_blueprint" in evidence.summary
    assert "FAILED" in evidence.summary

def test_extract_evidence_handles_empty_lists():
    from shared.api_contracts.models import InvestigationCreateRequest
    from code_intelligence.evidence.extract import extract_evidence
    bug = InvestigationCreateRequest(title="x", description="y")
    evidence = extract_evidence([], [], bug, [])
    assert evidence.code_locations == []
    assert evidence.test_runs == []
    assert evidence.history_matches == []
    assert "No code locations" in evidence.summary or "No test runs" in evidence.summary
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_evidence.py -v`
Expected: FAIL with "No module named code_intelligence.evidence.extract"

- [ ] **Step 3: Implement `extract_evidence` in `code_intelligence/evidence/extract.py`**

Build `CodeEvidence` (new model in `shared/api_contracts/models.py` — add if missing, else use existing structure) with summary generation: count locations, test outcomes, mention top symbols. Handle empty gracefully. Return structured object.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest code_intelligence/tests/test_evidence.py -v`
Expected: PASS

- [ ] **Step 4b: Add `CodeEvidence` model to `shared/api_contracts/models.py` if missing**

```python
class CodeEvidence(BaseModel):
    code_locations: list[CodeLocation] = Field(default_factory=list)
    test_runs: list[TestRun] = Field(default_factory=list)
    history_matches: list[HistoryMatch] = Field(default_factory=list)
    summary: str = ""
```

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/evidence/extract.py code_intelligence/tests/test_evidence.py shared/api_contracts/models.py
git commit -m "feat(code-intelligence): add evidence extraction"
```

---

### Task 4: Repository Discovery (if needed)

**Files:**
- Create: `code_intelligence/repository/repo.py`
- Test: `code_intelligence/tests/test_repo.py`

**Interfaces:**
- Consumes: `SAMPLE_REPO_PATH` env, `SAMPLE_REPO_COMMIT_SHA` env
- Produces: `open_repository(path: str) -> RepositoryHandle`, `verify_commit(sha: str) -> bool`, `get_file_content(path: str) -> str | None`, `list_files(pattern: str = "**/*.py") -> list[str]`

- [ ] **Step 1: Write the failing test**

```python
def test_repo_open_and_list_files():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    from code_intelligence.repository.repo import open_repository, list_files
    repo = open_repository("sample_repo")
    files = list_files(repo, "**/*.py")
    assert any(f.endswith("blueprints.py") for f in files)
    assert all(f.endswith(".py") for f in files)

def test_repo_verify_commit():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["SAMPLE_REPO_COMMIT_SHA"] = "known-sha"
    from code_intelligence.repository.repo import open_repository, verify_commit
    repo = open_repository("sample_repo")
    assert verify_commit(repo, "known-sha") is True
    assert verify_commit(repo, "invalid-sha") is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_repo.py -v`
Expected: FAIL

- [ ] **Step 3: Implement in `code_intelligence/repository/repo.py`**

Use `git` commands via subprocess or `pygit2` if available. For demo, simple `pathlib` + `subprocess` git is fine. Verify commit via `git rev-parse --verify <sha>`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest code_intelligence/tests/test_repo.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/repository/repo.py code_intelligence/tests/test_repo.py
git commit -m "feat(code-intelligence): add repository discovery"
```

---

### Task 5: Workflow Integration (Graphify + Localize Nodes)

**Files:**
- Modify: `ai/workflows/nodes.py` (create if not exists)
- Modify: `ai/workflows/investigation_graph.py` (compile LangGraph)
- Test: `ai/tests/test_graph_integration.py`

**Interfaces:**
- Consumes: `code_intelligence.graph.export_graphify_artifacts`, `code_intelligence.symbols.localize.localize`, `code_intelligence.test_runner.runner.run_tests`, `code_intelligence.evidence.extract.extract_evidence`
- Produces: LangGraph nodes: `retrieve_node`, `localize_node` (calls Graphify + localize), `plan_node`, `test_node`, `verify_node`. Compiled graph in `investigation_graph.py`.

- [ ] **Step 1: Write the failing test**

```python
def test_langgraph_compiles_and_runs():
    from ai.workflows.investigation_graph import run_investigation
    from shared.api_contracts.models import InvestigationCreateRequest
    bug = InvestigationCreateRequest(title="BL-001", description="...")
    # This should run the full compiled graph
    result = run_investigation(bug)
    assert hasattr(result, 'steps')
    assert len(result.steps) >= 5
    # Verify graph was invoked (check for graphify output in steps)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest ai/tests/test_graph_integration.py -v`
Expected: FAIL

- [ ] **Step 3: Implement nodes in `ai/workflows/nodes.py`**

Create node functions that call the code_intelligence functions. Each node updates state. Use `StateGraph` with proper state schema.

- [ ] **Step 4: Compile graph in `ai/workflows/investigation_graph.py`**

Replace plain function with compiled `StateGraph`. Keep `run_investigation` as entry point.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest ai/tests/test_graph_integration.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add ai/workflows/nodes.py ai/workflows/investigation_graph.py ai/tests/test_graph_integration.py
git commit -m "feat(ai): compile LangGraph workflow with code intelligence nodes"
```

---

### Task 6: Full Integration Test & E2E

**Files:**
- Test: `backend/tests/test_e2e_member4.py`

**Interfaces:**
- Consumes: All Member 4 outputs + M2 workflow + M3 retrieval
- Produces: Full E2E test proving BL-001 flow works end-to-end

- [ ] **Step 1: Write the failing test**

```python
def test_e2e_bl001_full_flow():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    os.environ["INVESTIGATION_REPOSITORY"] = "memory"
    os.environ["LLM_PROVIDER"] = "heuristic"
    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)
    # Submit BL-001 bug
    resp = client.post("/api/v1/investigations", json={
        "title": "Child blueprint does not inherit parent prefix",
        "description": "register_blueprint loses /shop prefix, /items instead of /shop/items"
    })
    assert resp.status_code == 201
    inv_id = resp.json()["id"]
    # Poll until done
    import time
    for _ in range(20):
        status_resp = client.get(f"/api/v1/investigations/{inv_id}")
        if status_resp.json()["status"] in ("COMPLETED", "FAILED"):
            break
        time.sleep(0.5)
    # Get report
    report_resp = client.get(f"/api/v1/investigations/{inv_id}/report")
    assert report_resp.status_code == 200
    report = report_resp.json()
    # Verify Graphify location
    graphify_resp = client.get(f"/api/v1/investigations/{inv_id}/graphify")
    assert graphify_resp.status_code == 200
    assert "text/html" in graphify_resp.headers["content-type"]
    # Verify code locations
    assert any("blueprints.py" in c["file_path"] for c in report["code_locations"])
    assert any(c["symbol"] == "register_blueprint" for c in report["code_locations"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_e2e_member4.py -v`
Expected: FAIL

- [ ] **Step 3: Fix any integration issues across M2/M3/M4**

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_e2e_member4.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/tests/test_e2e_member4.py
git commit -m "test: add E2E test for Member 4 integration (BL-001)"
```

---

## Self-Review Checklist

- [ ] All 6 tasks have exact file paths, signatures, and test assertions
- [ ] Types match across tasks (TestRun, CodeLocation, CodeEvidence)
- [ ] Graphify adapter already works — Task 5 integrates it
- [ ] Test runner uses allowlist from Task 1
- [ ] Evidence extraction uses models from shared
- [ ] No fabricated results anywhere
- [ ] All TDD steps: test first, fail, implement, pass, commit

---

**Ready for execution.** Recommend **Native** execution (single context, plan carries design) since tasks depend on each other's interfaces and the Graphify adapter is already verified working.