# Phase 2 — Code Intelligence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver Member 4's Phase 2 P0 scope — the evidence-backed fix loop's code-intelligence half: two clean revisions, pinned SHA end-to-end, per-test outcomes, the test-integrity guard, a deterministic verdict with policy snapshot, baseline/candidate comparison, a persisted code graph, change-impact analysis, a delegated patch agent in a sandbox, a draft-PR gate, and the review-decision write path.

**Architecture:** Member 4 owns `code_intelligence/` and `tests/`. All payloads use `shared/api_contracts/` models. Backend (M2) orchestrates and calls public functions only; retrieval (M3) owns schema/DB. Member 4 never imports another module's internals. The verdict is a pure function over validated facts; the repo's own runner is the only producer of pass/fail; the patch agent returns a diff and never runs tests.

**Tech Stack:** Python 3.11 (floor unchanged; patch agent uses `smolagents` ≥3.10 as the no-upgrade adapter, with an OpenHands adapter behind a flag for when the floor moves to ≥3.12), stdlib + `pytest`, `ruff` (line 100, py311), Docker (hardened, per MASTER.md §20.3.7), `git` CLI, `gh` CLI, `tree-sitter` only at P1.

**Spec:** `docs/PHASE2_PM_DECISIONS.md` §3–§5, §7, §8 · `docs/wayfinder/CODE_INTELLIGENCE_WAYFINDER.md` · `docs/MASTER.md` §14, §19, §20.3.3–§20.3.7, §24.

## Global Constraints

- Python ≥3.11; ruff line-length 100, target-version py311. `ruff check .` must exit 0.
- Cross-module only via `shared/api_contracts/models.py` and `shared/enums/status.py`. No internal imports across modules.
- Empty collections are `[]`, never `null`; never fabricate a result, a match, a location, a patch, a PR or a root cause. A stage that did not run is `SKIPPED` with a reason and appears in the report's limitations.
- No new dependencies beyond those this plan authorises (`smolagents` is authorised as the patch-agent adapter; `docker` is a host tool, not a Python dep). Anything else needs a PM decision.
- TDD: failing test first, watch fail, minimal implementation, watch pass, commit.
- Conventional commits: `feat(code-intelligence): ...`.
- Member 4 owns `code_intelligence/`, `tests/`, `sample_repo/`. Schema changes require M3 coordination + migration + `docs/database/DATABASE_DESIGN.md` update + team notice.
- Member 4 must **alert M2** when a backend/orchestration change is required; do not edit `backend/` or `ai/` internals. Flag via PR description + a note in `MEMBER4_DEV_LOG.md`.
- Docker is a hard prerequisite for the sandboxed patch agent and the hardened test sandbox (O-1 resolved: install Docker first). If Docker is absent, halt the sandboxed tasks rather than silently degrading — the degraded posture is a disclosed fallback only, not the default.

## Review Focus

1. **Test-integrity tampering** — deleted, skipped, or modified target tests must yield `NEEDS_REVIEW`, never `VERIFIED`. This is the acceptance test for the phase (tamper sub-steps 4c–4e).
2. **Command injection / path traversal** — allowlist must reject shell metacharacters, `..`, absolute paths outside the repo, non-pytest commands.
3. **Credential leakage** — no orchestrator credentials in the sandbox; the LLM is called from the orchestrator only; the patch agent receives a workspace path, bug statement and context pack — nothing else.
4. **Revision pinning** — every run record, evidence row and report names the SHA; `commit_sha == ""` or `None` on a completed run is a defect.
5. **Honest absence** — "store unavailable" ≠ "no match"; a stage that did not run is `SKIPPED`, never silently `PASSED`.
6. **BL-001 regression** — `localize()` must return `blueprints.py` + `register_blueprint` top-1.

---

## Task 0: Prerequisite gates (owner actions, not code)

**Files:** none (verification only)

- [ ] **Step 1: Verify Docker is installed and the daemon responds**

Run: `docker version`
Expected: exits 0 and reports both client and server. If it fails, **stop** — the sandboxed patch agent and the hardened test sandbox cannot be built. Escalate to the owner (O-1) before proceeding past Task 10.

- [ ] **Step 2: Verify `gh` can push to the fixture repository**

Run: `gh auth status`
Expected: authenticated as `sairaj2832-star` with `repo` scope, and the private fixture repo `sairaj2832-star/buglens-target-fixture` exists (create it only if the owner has approved O-2; otherwise halt Task 12).

- [ ] **Step 3: Confirm the Python floor decision**

The plan uses `smolagents` (≥3.10) as the patch-agent adapter so it runs on the current 3.11.7 floor without a project-wide change. The OpenHands adapter is implemented behind a flag and activated only when the floor moves to ≥3.12 (O-3). No `pyproject.toml` floor change in this plan.
Expected: no `pyproject.toml` change.

- [ ] **Step 4: Record gate results**

No commit. Record the gate results in `MEMBER4_DEV_LOG.md`.

---

## Task 1: Two clean revisions in `sample_repo`

**Files:**
- Modify: `sample_repo/` (git history inside the fixture)
- Create: `code_intelligence/tests/test_sample_repo_revisions.py`

**Interfaces:**
- Produces: revision `82d6feb` (buggy baseline, target test fails) and a new `fix/bl-001` commit (fixed, same target test passes), both clean, no uncommitted diffs.

- [ ] **Step 1: Write the failing test**

```python
def test_sample_repo_has_two_clean_revisions():
    import subprocess
    from pathlib import Path
    root = Path("sample_repo").resolve()
    log = subprocess.run(["git", "-C", str(root), "log", "--oneline"],
                         capture_output=True, text=True, check=True).stdout
    assert "buggy-baseline" in log
    assert "fix/bl-001" in log
    status = subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                            capture_output=True, text=True, check=True).stdout
    assert status.strip() == ""
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_sample_repo_revisions.py -v`
Expected: FAIL (only one commit exists today; the fix is an uncommitted working-tree diff).

- [ ] **Step 3: Commit the fix as a second revision**

Inside `sample_repo`: apply the reference fix held at `code_intelligence/oracle_reference/blueprints_fixed.py` (3 lines re-keying child routes under the combined prefix), stage, and commit as `fix/bl-001: inherit parent url_prefix in child blueprints`. Verify: target test fails on `82d6feb`, passes on `fix/bl-001`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest code_intelligence/tests/test_sample_repo_revisions.py -v`
Expected: PASS.

- [ ] **Step 5: Commit (outer repo)**

```bash
git add sample_repo code_intelligence/tests/test_sample_repo_revisions.py
git commit -m "feat(code-intelligence): add fixed revision to sample_repo for BL-001"
```

---

## Task 2: Pinned revision end to end

**Files:**
- Create: `code_intelligence/repository/repo.py` with `open_repository`, `verify_commit`, `checkout_revision`, `current_sha`
- Create: `code_intelligence/tests/test_repo_pinning.py`
- Modify: `code_intelligence/test_runner/runner.py` (accept and record a real SHA on every completed run)

**Interfaces:**
- Consumes: `SAMPLE_REPO_PATH` env
- Produces: `open_repository(path: str) -> RepositoryHandle`, `verify_commit(handle, sha: str) -> bool`, `checkout_revision(handle, sha: str) -> Path` (overlay copy; never mutates the host checkout), `current_sha(handle) -> str`.

- [ ] **Step 1: Write the failing test**

```python
def test_checkout_revision_isolates_host_checkout():
    import os
    os.environ["SAMPLE_REPO_PATH"] = "sample_repo"
    from code_intelligence.repository.repo import (
        open_repository, checkout_revision, current_sha,
    )
    repo = open_repository("sample_repo")
    host_sha = current_sha(repo)
    ws = checkout_revision(repo, "82d6feb")
    assert (Path(ws) / "src" / "tinyroute").is_dir()
    # host checkout working tree must be unchanged
    assert subprocess.run(["git", "-C", "sample_repo", "status", "--porcelain"],
                          capture_output=True, text=True).stdout.strip() == ""
    assert host_sha  # non-empty

def test_verify_commit_rejects_unknown_sha():
    from code_intelligence.repository.repo import open_repository, verify_commit
    repo = open_repository("sample_repo")
    assert verify_commit(repo, "82d6feb") is True
    assert verify_commit(repo, "0000000000000000000000000000000000000000") is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_repo_pinning.py -v`
Expected: FAIL with "No module named code_intelligence.repository.repo".

- [ ] **Step 3: Implement overlay checkout**

Use `git worktree add` or a copied directory under a temp root (host checkout is never mutated). `verify_commit` shells `git rev-parse --verify <sha>^{commit}`. `current_sha` shells `git rev-parse HEAD`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest code_intelligence/tests/test_repo_pinning.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/repository code_intelligence/tests/test_repo_pinning.py
git commit -m "feat(code-intelligence): add pinned-revision overlay checkout"
```

**M2 coordination note (alert):** the investigation record's `commit_sha` must be populated at intake by M2 from `current_sha`. Today `SAMPLE_REPO_COMMIT_SHA` is read by zero Python code. This plan does not edit `backend/`.

---

## Task 3: Per-test outcomes via JUnit XML

**Files:**
- Create: `code_intelligence/test_runner/junit_parser.py`
- Create: `code_intelligence/tests/test_junit_parser.py`
- Modify: `code_intelligence/test_runner/runner.py` (invoke pytest with `--junitxml`, attach `per_test`)
- Modify: `shared/api_contracts/models.py` (add `TestOutcomeDetail` model + `per_test` field on `TestRun` — contract change → update `docs/api/API_CONTRACTS.md`)

**Interfaces:**
- Produces: `parse_junit_xml(path: str) -> list[TestOutcomeDetail]` where `TestOutcomeDetail = {node_id: str, status: Literal["passed","failed","skipped","error"], duration_ms: int|None, message: str|None}`. `TestRun` gains `per_test: list[TestOutcomeDetail] = []`.

- [ ] **Step 1: Write the failing test**

```python
def test_junit_parser_extracts_per_test_status(tmp_path):
    from code_intelligence.test_runner.junit_parser import parse_junit_xml
    xml = """<testsuite>
      <testcase classname="tests.test_blueprints" name="test_a" time="0.01"/>
      <testcase classname="tests.test_blueprints" name="test_b" time="0.02"><failure message="boom"/></testcase>
      <testcase classname="tests.test_blueprints" name="test_c" time="0.00"><skipped/></testcase>
    </testsuite>"""
    p = tmp_path / "junit.xml"
    p.write_text(xml)
    out = parse_junit_xml(str(p))
    assert [(t.node_id, t.status) for t in out] == [
        ("tests/test_blueprints.py::tests.test_blueprints::test_a", "passed"),
        ("tests/test_blueprints.py::tests.test_blueprints::test_b", "failed"),
        ("tests/test_blueprints.py::tests.test_blueprints::test_c", "skipped"),
    ]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_junit_parser.py -v`
Expected: FAIL with "No module named ...junit_parser".

- [ ] **Step 3: Implement parser + runner change**

Runner adds `--junitxml=<tmp>/junit.xml` to the command it executes (the allowlist validates the *declared* command; the runner may append its own reporting flag), parses it in `finally` cleanup, attaches `per_test` to the returned `TestRun`. Empty list when the XML is absent — never `None`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_junit_parser.py code_intelligence/tests/test_runner.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/test_runner code_intelligence/tests/test_junit_parser.py shared/api_contracts/models.py docs/api/API_CONTRACTS.md
git commit -m "feat(code-intelligence): capture per-test outcomes via JUnit XML"
```

---

## Task 4: Test-integrity guard (the flagship)

**Files:**
- Create: `code_intelligence/verification/__init__.py`, `code_intelligence/verification/test_integrity.py`
- Create: `code_intelligence/tests/test_test_integrity.py`

**Interfaces:**
- Consumes: `TestRun.per_test` (Task 3)
- Produces: `hash_test_files(workspace: Path, test_files: list[str]) -> dict[str, str]` (sha256 of each file), and `compute_integrity(baseline: TestRun, candidate: TestRun, target_test_node_ids: list[str], baseline_test_hashes: dict[str, str], candidate_test_hashes: dict[str, str]) -> IntegrityResult` where `IntegrityResult = {test_executed: bool, test_not_skipped: bool, test_unmodified: bool, suite_not_shrunk: bool, reasons: list[str]}`.

Rules (PHASE2_PM_DECISIONS §5.3, exact):
- `test_executed`: every pinned node id appears in candidate `per_test` with status `passed`.
- `test_not_skipped`: no pinned node id has status `skipped` (missing counts as not executed).
- `test_unmodified`: hash equality per target test file between baseline and candidate revisions.
- `suite_not_shrunk`: candidate total collected ≥ baseline total collected.
- Reasons are named strings, e.g. `"the target test did not execute"`, `"the target test was skipped"`, `"the target test was modified since the baseline revision"`, `"the collected suite shrank versus the baseline"`.

- [ ] **Step 1: Write the failing test**

```python
def _run(statuses):
    from shared.api_contracts.models import TestRun, TestOutcome, TestOutcomeDetail
    total = len(statuses)
    passed = sum(1 for s in statuses if s == "passed")
    failed = sum(1 for s in statuses if s == "failed")
    skipped = sum(1 for s in statuses if s == "skipped")
    outcome = TestOutcome.PASSED if failed == 0 else TestOutcome.FAILED
    return TestRun(command="pytest", commit_sha="x", outcome=outcome, passed=passed,
                   failed=failed, skipped=skipped,
                   per_test=[TestOutcomeDetail(node_id=f"t::{i}", status=s) for i, s in enumerate(statuses)])

def test_integrity_detects_deleted_test():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run([])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.test_executed is False
    assert "the target test did not execute" in r.reasons

def test_integrity_detects_skipped_test():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run(["skipped"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.test_not_skipped is False
    assert "the target test was skipped" in r.reasons

def test_integrity_detects_modified_test():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run(["passed"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h2"})
    assert r.test_unmodified is False
    assert "modified" in " ".join(r.reasons)

def test_integrity_detects_shrunk_suite():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed", "failed"]), _run(["passed"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert r.suite_not_shrunk is False

def test_integrity_passes_clean_case():
    from code_intelligence.verification.test_integrity import compute_integrity
    base, cand = _run(["failed"]), _run(["passed"])
    r = compute_integrity(base, cand, ["t::0"], {"f.py": "h1"}, {"f.py": "h1"})
    assert all([r.test_executed, r.test_not_skipped, r.test_unmodified, r.suite_not_shrunk])
    assert r.reasons == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_test_integrity.py -v`
Expected: FAIL with "No module named code_intelligence.verification".

- [ ] **Step 3: Implement**

Pure functions, no I/O, no LLM. Hashing is the only filesystem touch and lives in `hash_test_files`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_test_integrity.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/verification code_intelligence/tests/test_test_integrity.py
git commit -m "feat(code-intelligence): add test-integrity guard (tamper detection)"
```

---

## Task 5: Deterministic verdict function with policy snapshot

**Files:**
- Create: `code_intelligence/verification/policy.py`, `code_intelligence/verification/verdict.py`
- Create: `code_intelligence/tests/test_verdict.py`

**Interfaces:**
- Produces: `VerdictPolicy(version: str, require_same_command: bool = True, require_untampered_target: bool = True)` (frozen Pydantic model; the snapshot carried into every report), `VerificationFacts(baseline_outcome: str, candidate_outcome: str, target_passed: bool, integrity_all_true: bool, same_command: bool, same_policy: bool)`, and `decide(facts: VerificationFacts, policy: VerdictPolicy) -> VerificationStatus`.

Decision table (strict wording per O-4):
| Condition | Verdict |
|---|---|
| candidate PASSED ∧ target passed ∧ integrity all true ∧ same command ∧ same policy | `VERIFIED` |
| baseline FAILED ∧ candidate FAILED (fix did not work), or candidate target failed | `NOT_VERIFIED` |
| any integrity flag false or command/policy mismatch | `NEEDS_REVIEW` |
| run could not execute (timeout, repo missing, sandbox down) | `BLOCKED` |

**Enum prerequisite:** `BLOCKED` does not exist on `VerificationStatus` today (`shared/enums/status.py` has only `VERIFIED/NOT_VERIFIED/NEEDS_REVIEW`). Add `BLOCKED = "BLOCKED"` to `VerificationStatus` — that is a shared-contract change: update `docs/api/API_CONTRACTS.md` + team notice in the same PR. The PM decision requires all four verdicts to be reachable, so this addition is mandatory, not optional.

- [ ] **Step 1: Write the failing test**

```python
from code_intelligence.verification.verdict import VerdictPolicy, VerificationFacts, decide
from shared.enums.status import VerificationStatus

POLICY = VerdictPolicy(version="p2-v1")

def _facts(**kw):
    defaults = dict(baseline_outcome="FAILED", candidate_outcome="PASSED",
                    target_passed=True, integrity_all_true=True,
                    same_command=True, same_policy=True)
    return VerificationFacts(**{**defaults, **kw})

def test_clean_pass_is_verified():
    assert decide(_facts(), POLICY) == VerificationStatus.VERIFIED

def test_tamper_is_needs_review_never_verified():
    for kw in (dict(integrity_all_true=False), dict(same_command=False), dict(same_policy=False)):
        assert decide(_facts(**kw), POLICY) == VerificationStatus.NEEDS_REVIEW

def test_buggy_revision_is_not_verified():
    assert decide(_facts(candidate_outcome="FAILED", target_passed=False), POLICY) == VerificationStatus.NOT_VERIFIED

def test_inconclusive_run_is_blocked():
    assert decide(_facts(candidate_outcome="INCONCLUSIVE"), POLICY) == VerificationStatus.BLOCKED
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_verdict.py -v`
Expected: FAIL with "No module named ...verdict".

- [ ] **Step 3: Implement pure function**

No LLM, no I/O. Policy snapshot is a frozen dataclass/Pydantic model with a `version` string; `decide` records which policy version produced the verdict (M2 persists it). Also add `BLOCKED = "BLOCKED"` to `VerificationStatus` in `shared/enums/status.py` and update `docs/api/API_CONTRACTS.md` in this same commit — the four-verdict requirement cannot pass without it.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_verdict.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/verification/policy.py code_intelligence/verification/verdict.py code_intelligence/tests/test_verdict.py
git commit -m "feat(code-intelligence): add deterministic verdict function with policy snapshot"
```

---

## Task 6: Baseline vs candidate comparison

**Files:**
- Create: `code_intelligence/verification/compare.py`
- Create: `code_intelligence/tests/test_compare.py`

**Interfaces:**
- Consumes: `compute_integrity` (Task 4), `decide` + `VerdictPolicy` (Task 5)
- Produces: `compare_runs(baseline: TestRun, candidate: TestRun, policy: VerdictPolicy, target_test_node_ids: list[str], baseline_test_hashes: dict[str, str], candidate_test_hashes: dict[str, str], *, same_command: bool, same_policy: bool) -> ComparisonResult` where `ComparisonResult = {verdict: VerificationStatus, integrity: IntegrityResult, policy_version: str, reasons: list[str]}`.

- [ ] **Step 1: Write the failing test**

```python
def test_compare_produces_verified_from_clean_pair():
    from code_intelligence.verification.compare import compare_runs
    from code_intelligence.verification.policy import VerdictPolicy
    from shared.enums.status import VerificationStatus
    # baseline: target failed; candidate: target passed; hashes equal; same command+policy
    result = compare_runs(baseline=..., candidate=..., policy=VerdictPolicy(version="p2-v1"),
                          target_test_node_ids=["tests/test_blueprints.py::test_child_inherits_parent_prefix"],
                          baseline_test_hashes={"tests/test_blueprints.py": "h"},
                          candidate_test_hashes={"tests/test_blueprints.py": "h"},
                          same_command=True, same_policy=True)
    assert result.verdict == VerificationStatus.VERIFIED
    assert result.policy_version == "p2-v1"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_compare.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement**

Pure composition: build `VerificationFacts` from the two `TestRun`s + integrity result, call `decide`. No I/O.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_compare.py -v`
Expected: PASS (and Tasks 4–5 tests still pass).

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/verification/compare.py code_intelligence/tests/test_compare.py
git commit -m "feat(code-intelligence): add baseline-vs-candidate comparison"
```

---

## Task 7: Persisted code graph (`code_nodes` + `code_edges`) — M3 coordination required

**Files:**
- Modify: `database/schema.sql` + Create: `database/migrations/000N_code_graph.sql` (M3 leads; Member 4 proposes)
- Create: `code_intelligence/graph/persisted_graph.py`
- Create: `code_intelligence/tests/test_persisted_graph.py`
- Update: `docs/database/DATABASE_DESIGN.md`

**Interfaces:**
- Produces: dataclasses `CodeNode(repo, kind, key, loc, id=None)` and `CodeEdge(src_key, edge_type, dst_key, source, graph_version, confidence=1.0, evidence_id=None)`, plus `upsert_nodes(repo, nodes: list[CodeNode]) -> None`, `upsert_edges(repo, edges, graph_version: str) -> None`, `load_edges(repo: str, graph_version: str) -> list[CodeEdge]`.

Schema (MASTER.md §17, exact):

```sql
CREATE TABLE code_nodes (
  id        bigserial PRIMARY KEY,
  repo      text NOT NULL,
  kind      text NOT NULL,   -- file|function|class|test|commit|pr|release
  key       text NOT NULL,
  loc       jsonb,           -- {start_byte,end_byte,start_line,end_line}
  UNIQUE (repo, kind, key)
);
CREATE TABLE code_edges (
  src_id bigint REFERENCES code_nodes(id),
  edge_type text NOT NULL,    -- modifies|def_use|covers|fixed_by|in_release|authored
  dst_id bigint REFERENCES code_nodes(id),
  source text NOT NULL,       -- observed_git|derived_ts|coverage_run|observed_graphify
  graph_version text NOT NULL,-- git SHA of the indexed tree
  observed_at timestamptz NOT NULL DEFAULT now(),
  confidence real, evidence_id text,
  PRIMARY KEY (src_id, edge_type, dst_id)
);
```

- [ ] **Step 1: Write the failing test**

```python
def test_upsert_nodes_is_idempotent(db_fixture):
    from code_intelligence.graph.persisted_graph import CodeNode, upsert_nodes
    nodes = [CodeNode(repo="tinyroute", kind="file", key="src/tinyroute/blueprints.py")]
    upsert_nodes("tinyroute", nodes)
    upsert_nodes("tinyroute", nodes)  # duplicate guard, no error, still one row
    rows = db_fixture.fetch("SELECT key FROM code_nodes WHERE repo='tinyroute'")
    assert len(rows) == 1

def test_load_edges_filters_by_graph_version(db_fixture):
    from code_intelligence.graph.persisted_graph import CodeEdge, upsert_edges, load_edges
    upsert_edges("tinyroute", [CodeEdge("a", "calls", "b", "derived_ts", "sha-A")], "sha-A")
    upsert_edges("tinyroute", [CodeEdge("a", "calls", "c", "derived_ts", "sha-B")], "sha-B")
    assert len(load_edges("tinyroute", "sha-A")) == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_persisted_graph.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement against M3's DB handle**

Member 4 does not create tables at runtime. Sequentialcoordination: propose the migration to M3 in a shared PR; M3 merges migration + schema + doc update. Tests run against the demo SQLite mirror of the schema (coordinate the DDL mirror with M3) or a pytest fixture DB.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_persisted_graph.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/graph/persisted_graph.py code_intelligence/tests/test_persisted_graph.py
git commit -m "feat(code-intelligence): add persisted code graph access layer"
# separate PR/commit by M3: migration + schema + DATABASE_DESIGN.md + team notice
```

---

## Task 8: Graphify → persisted-graph ingest

**Files:**
- Create: `code_intelligence/graph/graphify_to_db.py`
- Create: `code_intelligence/tests/test_graphify_to_db.py`
- Modify: `code_intelligence/graph/graphify_adapter.py` (expose the parsed `nodes`/`links` JSON it already produces)

**Interfaces:**
- Consumes: `upsert_nodes`, `upsert_edges` (Task 7); Graphify artifact JSON (existing adapter)
- Produces: `ingest_graphify(repo: str, artifact_json: dict, graph_version: str) -> IngestStats` where `IngestStats = {nodes_written: int, edges_written: int, skipped: int}`. Maps Graphify `nodes`/`links` into `code_nodes`/`code_edges` with `source="observed_graphify"`. Idempotent via `UNIQUE(repo, kind, key)`.

- [ ] **Step 1: Write the failing test**

```python
def test_ingest_graphify_maps_links_to_edges(db_fixture):
    from code_intelligence.graph.graphify_to_db import ingest_graphify
    payload = {"nodes": [{"id": "a", "file": "x.py"}, {"id": "b", "file": "y.py"}],
               "links": [{"source": "a", "target": "b", "relation": "calls"}]}
    stats = ingest_graphify("tinyroute", payload, "deadbeef")
    assert stats.nodes_written == 2
    assert stats.edges_written == 1
    stats2 = ingest_graphify("tinyroute", payload, "deadbeef")
    assert stats2.edges_written == 1  # idempotent re-ingest
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_graphify_to_db.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement**

Graphify feeds the tables; it is never the system of record. Record provenance `source="observed_graphify"`, `graph_version=repo SHA` (Gap 2 from MASTER.md §20.3.4: Graphify records no SHA — this adapter wraps ingestion to capture it).

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_graphify_to_db.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/graph code_intelligence/tests/test_graphify_to_db.py
git commit -m "feat(code-intelligence): ingest graphify edges into persisted code graph"
```

---

## Task 9: Change-impact analysis (direct + transitive)

**Files:**
- Create: `code_intelligence/change_impact/__init__.py`, `code_intelligence/change_impact/models.py`, `code_intelligence/change_impact/analyzer.py`
- Create: `code_intelligence/tests/test_change_impact.py`

**Interfaces:**
- Consumes: `load_edges` (Task 7)
- Produces: `ImpactEdge(src: str, dst: str, edge_type: str, source: str, confidence: float, graph_version: str, evidence_id: str | None, depth: int)`, `ImpactReport(direct: list[ImpactEdge], transitive: list[ImpactEdge], affected_tests: list[str], disclaimer: str)`, and `analyze_impact(repo: str, changed_symbols: list[str], graph_version: str, max_depth: int = 2) -> ImpactReport`.

Rules (PHASE2_PM_DECISIONS §5.4):
- Direct = depth 1 from changed symbols; transitive = depth 2..`max_depth` (capped at 3).
- Every edge carries `source`, `confidence`, `graph_version`, `evidence_id`.
- `disclaimer` is exactly: *"Absence of an edge is not evidence of absence."*
- Never used for test selection — `affected_tests` is populated only from coverage rows when they exist (P2); today it is `[]` with a note.

- [ ] **Step 1: Write the failing test**

```python
def test_impact_distinguishes_direct_from_transitive(edges_fixture):
    from code_intelligence.change_impact.analyzer import analyze_impact
    report = analyze_impact("tinyroute", ["register_blueprint"], "sha-A", max_depth=2)
    direct_keys = {e.dst for e in report.direct}
    transitive_keys = {e.dst for e in report.transitive}
    assert "blueprints.py" in direct_keys
    assert "routes.py" in transitive_keys
    assert not (direct_keys & transitive_keys)
    for e in report.direct + report.transitive:
        assert e.source and e.graph_version == "sha-A"
    assert "Absence of an edge" in report.disclaimer

def test_impact_caps_depth():
    from code_intelligence.change_impact.analyzer import analyze_impact
    report = analyze_impact("tinyroute", ["register_blueprint"], "sha-A", max_depth=1)
    assert report.transitive == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_change_impact.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement reverse traversal over `code_edges`**

Reverse BFS/recursive CTE (the SQL is specified at `TECHNICAL_ARCHITECTURE.md:247-263`) over the adapter from Task 7, capped at `max_depth`. Depth-1 edges land in `direct`, deeper in `transitive`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_change_impact.py -v`
Expected: PASS.

- **Review-Focus test (added here per §Review Focus 6):** `test_impact_tests_not_used_for_selection` — asserts `analyze_impact(...)` returns `affected_tests == []` and that the module exposes no function accepting a test list to select. Pins "impact is for the reviewer, not the runner."

- **Test for tamper detection of disclaimer (per Review Focus 1):** assert the disclaimer string is present verbatim in `ImpactReport.disclaimer` — pins the coverage disclaimer against silent removal.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/change_impact code_intelligence/tests/test_change_impact.py
git commit -m "feat(code-intelligence): add change-impact analysis (direct + transitive)"
```

---

## Task 10: `PatchAgent` protocol + smolagents adapter (OpenHands flag-gated)

**Files:**
- Create: `code_intelligence/patch_agent/__init__.py`, `protocol.py`, `smolagents_adapter.py`, `openhands_adapter.py`
- Create: `code_intelligence/tests/test_patch_agent_protocol.py`

**Interfaces:**
- Produces: `PatchAgent` (Protocol) with `generate_patch(bug_statement: str, context_pack: dict, workspace_path: str) -> PatchResult`; `PatchResult(diff: str, files_changed: list[str], agent_runtime: str, ran_tests: bool = False)`. `build_patch_agent(provider: Literal["smolagents","openhands"] | None = None) -> PatchAgent` selects by env (`PATCH_AGENT_PROVIDER`) with `smolagents` default; `openhands` raises `RuntimeError` on Python <3.12.

Invariants (MASTER.md §20.3.5, enforced by tests):
- Receives workspace path + bug statement + cited context pack; returns a diff. Nothing else.
- **Never runs the test suite.** Never touches Jira. Never commits/pushes/branches/merges.
- Must not receive orchestrator credentials — the LLM call happens with a scoped key passed explicitly, never `os.environ` wholesale.

- [ ] **Step 1: Write the failing test**

```python
def test_protocol_contract_shape():
    from code_intelligence.patch_agent.protocol import PatchResult
    r = PatchResult(diff="--- a/f\n+++ b/f\n", files_changed=["f.py"], agent_runtime="smolagents")
    assert r.ran_tests is False
    assert r.diff.startswith("---")

def test_openhands_adapter_refuses_on_py311():
    import sys
    if sys.version_info >= (3, 12):
        import pytest
        pytest.skip("only meaningful below 3.12")
    with pytest.raises(RuntimeError, match="3.12"):
        from code_intelligence.patch_agent.openhands_adapter import OpenHandsPatchAgent
        OpenHandsPatchAgent()

def test_smolagents_adapter_does_not_run_tests(tmp_path, monkeypatch):
    # stub the agent so no network/LLM is touched; assert generate_patch never
    # invokes a subprocess running pytest
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_patch_agent_protocol.py -v`
Expected: FAIL with "No module named code_intelligence.patch_agent".

- [ ] **Step 3: Implement protocol + smolagents adapter**

The smolagents adapter binds file-edit tools to `workspace_root=workspace_path` and produces the diff via `git diff` in the workspace (returning the candidate patch). Add `smolagents>=1.26` to a new optional extra `[project.optional-dependencies] patch-agent = ["smolagents>=1.26"]` — authorised by PHASE2 §5.1 fallback. OpenHands adapter raises clearly on Python <3.12 (verified: `openhands-sdk` 1.57.0 requires ≥3.12).

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_patch_agent_protocol.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/patch_agent code_intelligence/tests/test_patch_agent_protocol.py pyproject.toml
git commit -m "feat(code-intelligence): add patchagent protocol with smolagents adapter (openhands flag-gated)"
```

---

## Task 11: Hardened Docker sandbox runner

**Files:**
- Create: `code_intelligence/sandbox/__init__.py`, `policy.py`, `runner.py`
- Create: `docker/sandbox.Dockerfile` (closes defect D6 — the file referenced by MASTER.md §16 that does not exist)
- Create: `code_intelligence/tests/test_sandbox_policy.py`, `code_intelligence/tests/test_sandbox_runner.py`

**Interfaces:**
- Produces: `required_flags() -> list[str]` (the exact non-negotiable flag set), `run_in_sandbox(workspace_path: str, command: list[str], image: str, timeout_s: int = 300) -> SandboxResult` where `SandboxResult = {exit_code: int | None, stdout_tail: str, stderr_tail: str, timed_out: bool, container_id: str, image: str}`.

Posture (MASTER.md §20.3.7 — every flag, non-negotiable): `--read-only` base + overlay upperdir; `--user 65534:65534`; `--cap-drop=ALL`; `--security-opt=no-new-privileges:true`; `--security-opt=seccomp=builtin`; `--pids-limit=512`; `--memory=4g --memory-swap=4g`; `--cpus=2`; `--cgroupns=private`; `--init`; `--tmpfs /tmp:rw,noexec,nosuid,nodev,size=1g`; `--network=<internal>`; host-side wall-clock kill; one container per task, never reused after a timeout; results crossing back = stdout tail + exit code + diff only; never `--privileged`; never mount `docker.sock`; never credentials in the container. Each execution writes a `sandbox_runs` audit row (repo, SHA, image, command, exit code, timeout flag, timings).

**Env sanitisation guard (closes defect D6):** the container env is never `os.environ`. Build an explicit allow-list env (`PATH`, `PYTHONHASHSEED`, `PYTEST_ADDOPTS`, `HOME=/tmp`) and assert in a test that none of `OPENROUTER_API_KEY`, `GITHUB_TOKEN`, `JIRA_API_TOKEN`, `AWS_*`, `AZURE_*` can appear in it even if present in `os.environ`.

- [ ] **Step 1: Write the failing test**

```python
def test_required_flags_complete_and_without_forbidden():
    from code_intelligence.sandbox.policy import required_flags
    flags = required_flags()
    required = ["--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges:true",
                "--security-opt=seccomp=builtin", "--pids-limit=512", "--memory=4g",
                "--memory-swap=4g", "--cpus=2", "--cgroupns=private", "--init"]
    for f in required:
        assert f in flags
    assert "--privileged" not in flags
    assert not any("docker.sock" in f for f in flags)

def test_sandbox_env_never_contains_credentials(monkeypatch):
    from code_intelligence.sandbox.policy import sandbox_env
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-secret")
    monkeypatch.setenv("GITHUB_TOKEN", "gh-secret")
    env = sandbox_env()
    assert "sk-secret" not in str(env)
    assert "gh-secret" not in str(env)
    assert "OPENROUTER_API_KEY" not in env and "GITHUB_TOKEN" not in env
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_sandbox_policy.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement policy + runner + Dockerfile**

Policy module owns flags + env allow-list (pure, unit-tested). Runner assembles `docker run`, enforces a host-side wall-clock kill via subprocess timeout, and records a `sandbox_runs` row through M3's DB handle (the table arrives with the Task 7 migration). Tests cover policy + env + argument assembly; the live `docker run` path is exercised in the Task 16 gate, not unit tests.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_sandbox_policy.py code_intelligence/tests/test_sandbox_runner.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/sandbox docker/sandbox.Dockerfile code_intelligence/tests/test_sandbox_policy.py code_intelligence/tests/test_sandbox_runner.py
git commit -m "feat(code-intelligence): add hardened docker sandbox runner and policy"
```

---

## Task 12: Draft-PR creation (approval-gated)

**Files:**
- Create: `code_intelligence/pr/__init__.py`, `draft_pr.py`
- Create: `code_intelligence/tests/test_draft_pr.py`

**Interfaces:**
- Produces: `build_pr_body(*, bug: str, locations: list, baseline: TestRun | None, candidate: TestRun | None, impact: ImpactReport | None, risks: list[str], limitations: list[str]) -> str` (pure) and `open_draft_pr(target_repo: str, branch: str, title: str, body: str, patch_path: str) -> DraftPRResult` where `DraftPRResult = {pr_url, pr_number, draft: True, merged: False}`.

Contract (PHASE2 §5.2): the PR is **always** opened `--draft`; the body carries bug report, located code, baseline + candidate test results with commands and exit codes, per-test outcome diff, impact report, unresolved risks, limitations; BugLens never merges.

- [ ] **Step 1: Write the failing test**

```python
def test_pr_body_carries_evidence():
    from code_intelligence.pr.draft_pr import build_pr_body
    body = build_pr_body(bug="BL-001", locations=[], baseline=None, candidate=None,
                         impact=None, risks=[], limitations=["synthetic data"])
    assert "## Evidence" in body
    assert "## Limitations" in body
    assert "BL-001" in body

def test_draft_flag_is_always_true():
    from code_intelligence.pr.draft_pr import DraftPRResult
    r = DraftPRResult(pr_url="https://...", pr_number=1)
    assert r.draft is True and r.merged is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_draft_pr.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement body builder + thin `gh` wrapper**

Body builder is pure and fully unit-tested. `open_draft_pr` shells `gh pr create --draft` in a thin wrapper not exercised by unit tests (integration-gated on Task 0 Step 2).

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_draft_pr.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/pr code_intelligence/tests/test_draft_pr.py
git commit -m "feat(code-intelligence): add draft-pr creation carrying evidence, never merged"
```

**Owner approval (O-2) required before any live `gh pr create` call.**

---

## Task 13: Review-decision write path

**Files:**
- Create: `code_intelligence/review/__init__.py`, `decisions.py`
- Create: `code_intelligence/tests/test_review_decisions.py`

**Interfaces:**
- Produces: `record_review_decision(investigation_id: str, decision: ReviewDecision, reviewer: str, notes: str, policy_version: str, db) -> None`. Accepts `APPROVED`, `REJECTED`, `CHANGES_REQUESTED`, and abstention (`DECISION_ABSTAIN` — add to `shared/enums/status.py` if absent; that is a shared enum addition → doc update + team notice).

- [ ] **Step 1: Write the failing test**

```python
def test_review_decision_persists(db_fixture):
    from code_intelligence.review.decisions import record_review_decision
    from shared.enums.status import ReviewDecision
    record_review_decision("inv-1", ReviewDecision.APPROVED, "reviewer-a", "ok", "p2-v1", db_fixture)
    rows = db_fixture.fetch("SELECT * FROM review_decisions WHERE investigation_id='inv-1'")
    assert len(rows) == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_review_decisions.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement against M3's DB handle**

`review_decisions` is declared in the schema but never written today — this task closes that gap. Rejections stored here feed threshold retuning later.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_review_decisions.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add code_intelligence/review code_intelligence/tests/test_review_decisions.py
git commit -m "feat(code-intelligence): add review-decision write path"
```

---

## Task 14: BL-001 localization regression (verify, do not reimplement)

**Files:**
- Modify: `code_intelligence/tests/test_localize.py` (add one regression test)

- [ ] **Step 1: Write the failing assertion**

```python
def test_bl001_localizes_to_blueprints_register_blueprint():
    from code_intelligence.symbols.localize import localize
    locs = localize("Child blueprint does not inherit parent prefix",
                    "register_blueprint loses /shop prefix")
    assert locs, "no localization returned"
    assert locs[0].file_path.endswith("blueprints.py")
    assert locs[0].symbol == "register_blueprint"
```

- [ ] **Step 2: Run test — expected to already pass**

Run: `pytest code_intelligence/tests/test_localize.py -v`
Expected: PASS. If it fails, fix `localize()`; never weaken the test.

- [ ] **Step 3: Commit**

```bash
git add code_intelligence/tests/test_localize.py
git commit -m "test(code-intelligence): pin BL-001 localization to blueprints.py/register_blueprint"
```

---

## Task 15: Tamper demonstration — the phase's acceptance test

**Files:**
- Create: `code_intelligence/tests/test_tamper_demo.py`

**Interfaces:** consumes `compare_runs` (Task 6), `hash_test_files` (Task 4), the overlay checkout (Task 2), and the runner (Task 3). No new production code.

- [ ] **Step 1: Write the five sub-step tests (PHASE2 §3.1, exact)**

```python
TARGET = "tests/test_blueprints.py::TestNestedBlueprintPrefix::test_child_inherits_parent_prefix"

def test_4a_fixed_revision_is_verified():          # fixed rev → target PASSED → VERIFIED
def test_4b_buggy_revision_is_not_verified():      # buggy rev → target FAILED → NOT_VERIFIED
def test_4c_deleted_test_is_needs_review():        # delete target, keep fix, rerun → NEEDS_REVIEW, reason "did not execute"
def test_4d_skipped_test_is_needs_review():        # pytest.skip target → NEEDS_REVIEW, reason "skipped"
def test_4e_modified_test_is_needs_review():       # edit target to always pass → NEEDS_REVIEW, reason "modified"
```

Each sub-step: real runner execution at the relevant revision via the Task 2 overlay checkout, per-test outcomes via Task 3, integrity + verdict via Tasks 4–5. 4c/4d/4e assert the *named reason* string, not just the status.

- [ ] **Step 2: Run to verify fail-first (before Tasks 1–6 exist)**

Run: `pytest code_intelligence/tests/test_tamper_demo.py -v`
Expected: FAIL initially; this test is the integration gate that Tasks 1–6 make pass.

- [ ] **Step 3: Verify all five pass after Tasks 1–6**

Run: `pytest code_intelligence/tests/test_tamper_demo.py -v`
Expected: 5 PASS.

- [ ] **Step 4: Commit**

```bash
git add code_intelligence/tests/test_tamper_demo.py
git commit -m "test(code-intelligence): add tamper demonstration (phase-2 acceptance test)"
```

---

## Task 16: Honest retrieval consumption + end-to-end verification

**Files:**
- Create: `code_intelligence/repository/file_index.py`
- Create: `code_intelligence/tests/test_file_index.py`

**Interfaces:**
- Produces: `files_in_repo(repo_root: str | Path) -> set[str]` and `intersect_with_repo(repo_root, affected_files: list[str]) -> list[str]` (preserves order, drops files that do not exist in the analysed repo).

- [ ] **Step 1: Write the failing test**

```python
def test_intersect_drops_nonexistent_files():
    from code_intelligence.repository.file_index import intersect_with_repo
    assert intersect_with_repo(
        "sample_repo",
        ["sample_repo/src/tinyroute/blueprints.py", "sample_repo/nope.py"],
    ) == ["sample_repo/src/tinyroute/blueprints.py"]

def test_intersect_empty_list_is_empty_not_none():
    from code_intelligence.repository.file_index import intersect_with_repo
    assert intersect_with_repo("sample_repo", []) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest code_intelligence/tests/test_file_index.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement**

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest code_intelligence/tests/test_file_index.py -v`
Expected: PASS.

- [ ] **Step 5: Full-suite verification gate**

Run: `pytest code_intelligence/tests -q` → all pass
Run: `pytest backend/tests ai/tests retrieval/tests code_intelligence/tests shared/tests tests -q` → 212 + new tests, 0 failures
Run: `ruff check .` → exit 0
Run: `cd frontend && npm run build` → succeeds (unchanged code; confirms no cross-module breakage)

- [ ] **Step 6: Commit**

```bash
git add code_intelligence/repository/file_index.py code_intelligence/tests/test_file_index.py
git commit -m "feat(code-intelligence): add repo file-existence check for honest retrieval"
```

**M3 coordination note (alert):** M3 should call `intersect_with_repo` when assembling `affected_files` on historical matches, so a match can never seed localisation of a file that is absent from the analysed repo (acceptance-list item). M2 should wire "store unavailable ≠ no match" on the retrieval stage.

---

## M2/M3 coordination alerts (Member 4 does not edit `backend/`, `ai/`, `retrieval/`)

To make P0 work end to end, the following are required from M2 and M3. Flag in PR descriptions and `MEMBER4_DEV_LOG.md`:

1. **M2 — pinned revision at intake:** populate `InvestigationCreateRequest.commit_sha` from `current_sha()` (Task 2). Today `SAMPLE_REPO_COMMIT_SHA` is read by zero Python code and `commit_sha` is `""`/`null` everywhere.
2. **M2 — four new pipeline stages:** `propose → verify → impact → review` (MASTER.md §9). Member 4 supplies the public functions; M2 wires them.
3. **M2 — report surface:** expose `per_test` outcomes, integrity reasons, `policy_version`, and the impact report on `ReportResponse` (contract change → `docs/api/API_CONTRACTS.md` in the same PR).
4. **M2 — review write path:** call `record_review_decision` from the review endpoint.
5. **M3 — schema:** `code_nodes`, `code_edges`, `sandbox_runs` migration (Task 7) + `docs/database/DATABASE_DESIGN.md` + team notice.
6. **M3 — retrieval honesty:** "store unavailable" ≠ "no match"; use `intersect_with_repo` for `affected_files`.

## Deferred (P1/P2 — explicitly not in this plan)

- **P1:** tree-sitter parsing + `tree-sitter-language-pack`, personalised PageRank (networkx, only if it beats current ranking on the frozen benchmark), structural chunking with sliding-window fallback. Implement per MASTER.md §20.3.3 after P0.
- **P2:** coverage instrumentation → `coverage_map`, missing-regression-test detection, coverage-guided test generation, duplicate/regression/triage/release-risk detection, live Jira/Confluence/GitHub ingestion, LangGraph orchestration with checkpointing, MCP server, dataset-agnostic evaluation harness.

## Out of scope (permanently)

Autonomous merge/deploy · graph database (Neo4j/AGE) · GraphRAG · semantic KG · LLM-extracted edges · full static call graph · component dependency graph · LSP core · "PyAgent" · React upgrades (frontend is Member 1's locked scope).

---

*Plan saved per writing-plans convention. Implementation proceeds task-by-task via subagent-driven-development or executing-plans, one fresh subagent + reviewer per task.*
