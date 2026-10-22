# Code-Intelligence / Plane-B Audit — BugLens

**Scope:** repository-intelligence, code-analysis and test-execution plane ("Plane B — Testing / Solving Intelligence", `docs/MASTER.md` §11, §13, §20.3).
**Date:** 2026-10-20
**Method:** read-only inspection. No file was modified except this report. No server was started, no test suite was executed, no `graphify` CLI was invoked.
**Convention:** every claim carries `path:line`. Where I could not verify something, it is marked **UNVERIFIED**.

---

## 0. Executive summary (detail in sections 1–10)

| Area | Verdict |
|---|---|
| Real repository indexer | **Yes, but Python-`ast`-only.** `tree-sitter` is **not** used; no byte offsets; no multi-language. |
| Pinned revision / `graph_version` | **Missing.** No SHA is ever read from git. `SAMPLE_REPO_COMMIT_SHA` is read by nothing. |
| Structural chunking | **Missing** (repo-level). Retrieval chunks are Markdown sections, not AST chunks. |
| Personalised PageRank (networkx) | **Missing.** Zero networkx usage in the codebase. |
| Localisation | **Real and deterministic** — weighted term overlap, file+line+symbol, ranked, LLM-free. |
| Test execution | **Real, but runs as the current user with no isolation and inherits all backend secrets.** |
| Coverage | **Entirely missing.** Not a dependency, not a table, not a code path. |
| Graphify | **Genuinely integrated** as a subprocess call with an offline/deterministic contract; **never loaded into `code_nodes`/`code_edges`** (those tables do not exist). |
| Evidence extraction | **Implemented but never called from the pipeline.** No `evidence_id`, no per-record SHA. |
| Sample repo | **Toy** — 235 LOC, 13 test functions, 1 git commit, **0** files in `inputs/issues` and `inputs/history`. |

---

## 1. REPOSITORY INDEXING

### 1.1 Is there a real repository indexer? — **Yes, Python-`ast` only**

`code_intelligence/parsing/ast_indexer.py` is a 28-line file. Its entire body:

```python
# code_intelligence/parsing/ast_indexer.py:1-28
"""AST-based symbol indexer (stdlib only, no network, no LLM)."""
...
def index_symbols(repo_path: str | Path) -> list[Symbol]:
    """Map function/class graph nodes under `repo_path` to :class:`Symbol`.
    ...
    """
    graph = build_repo_graph(repo_path)
    return [
        Symbol(
            file_path=node.file_path,
            name=node.symbol,
            kind=node.kind,
            start_line=node.start_line,
            end_line=node.end_line,
        )
        for node in graph.nodes
        if node.kind in ("function", "class") and node.symbol
    ]
```

**Entry point quoted verbatim:** `code_intelligence/parsing/ast_indexer.py:11` — `def index_symbols(repo_path: str | Path) -> list[Symbol]:`, delegating to `build_repo_graph` at `code_intelligence/parsing/ast_indexer.py:17`.

The real work is in `code_intelligence/graph/builder.py:73-149` — `build_repo_graph(repo_path: str | Path) -> RepoGraph`.

### 1.2 Is tree-sitter actually used? — **NO**

- The only `tree_sitter` mention in the entire `code_intelligence/` package is a *future* note: `code_intelligence/parsing/README.md:7` — "`tree_sitter.py` — (later) multi-language parser adapter behind the same interface." **That file does not exist** (`code_intelligence/parsing/` contains only `__init__.py`, `ast_indexer.py`, `README.md`).
- The indexer imports **stdlib `ast`**: `code_intelligence/graph/builder.py:5` — `import ast`; `code_intelligence/graph/builder.py:117` — `tree = ast.parse(source, filename=_display_path(path))`.
- Neither `tree_sitter` nor `tree_sitter_language_pack` is imported anywhere in the repository (verified by `rg -i "tree_sitter|tree-sitter"` over all non-`.pyc` files: the only hits are docs — `docs/TECHNICAL_ARCHITECTURE.md:176`, `docs/MASTER.md:653`, `docs/MASTER.md:696`, `code_intelligence/README.md:30`, `code_intelligence/parsing/README.md:7`).
- `tree_sitter` **is** importable in the ambient system Python (`C:\Users\LTB2832\AppData\Local\Programs\Python\Python311\Lib\site-packages\tree_sitter`), and `tree_sitter_language_pack` is **not**. Neither is declared in `pyproject.toml` (`pyproject.toml:11-45` — dependencies are `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`; extras `db`/`ml`/`ai`/`dev`). So even if the code wanted it, the project does not depend on it.
- `code_intelligence/README.md:30` states the intent: "Source parsing and symbol extraction (Python `ast` first; tree-sitter later)."

**Grammar coverage: Python only.** `code_intelligence/graph/builder.py:94-97`:
```python
    py_files = sorted(
        (p for p in root.rglob("*.py") if p.is_file()),
        key=lambda p: p.as_posix(),
    )
```
`code_intelligence/IMPL_LOG.md:51-52` confirms: "Python-only indexing (*.py via ast; non-Python ignored; >500KB or malformed files skipped and counted)".

### 1.3 Does it extract files/functions/classes/tests with byte offsets and line numbers?

| Entity | Extracted? | Evidence |
|---|---|---|
| `file` node | Yes | `code_intelligence/graph/builder.py:123` — `graph.nodes.append(GraphNode(kind="file", file_path=_display_path(path)))` |
| `class` | Yes | `code_intelligence/graph/builder.py:29-30` — `symbols.append(("class", node.name, node.lineno, node.end_lineno))` |
| `function` (incl. methods) | Yes | `code_intelligence/graph/builder.py:32-35` |
| **`test`** | **NO** | `code_intelligence/graph/models.py:11` — `kind: Literal["file", "class", "function"]`. There is no `"test"` kind anywhere. `code_intelligence/graph/builder.py:23-36` (`_file_symbols`) never distinguishes a test function. `MASTER.md:396` requires `test` nodes from "tree-sitter + test framework discovery". **Not implemented.** |
| **Byte offsets** | **NO** | `code_intelligence/symbols/model.py:8-14` — `Symbol` has only `file_path, name, kind, start_line, end_line`. `code_intelligence/graph/models.py:9-15` — `GraphNode` has `start_line`/`end_line` only. `MASTER.md:395` requires "`repo:path::symbol` + byte offsets"; `MASTER.md:564` requires `loc jsonb -- {start_byte,end_byte,start_line,end_line}`. **Byte offsets are absent.** |
| **Line numbers** | **Yes** | `ast` `lineno`/`end_lineno` → `code_intelligence/graph/builder.py:130-133` |

### 1.4 Is there a fallback when the parse has errors? — **Yes: skip-and-count (not a fallback parser)**

```python
# code_intelligence/graph/builder.py:108-120
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                graph.skipped_files += 1
                continue
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            graph.skipped_files += 1
            continue
        try:
            tree = ast.parse(source, filename=_display_path(path))
        except (SyntaxError, ValueError):
            graph.skipped_files += 1
            continue
```

So a malformed file is **dropped entirely** (no partial symbol extraction, no line-window fallback). The count lands in `RepoGraph.skipped_files` (`code_intelligence/graph/models.py:29`).

`MASTER.md:655` / `MASTER.md:698` require "sliding-window fallback on `ERROR` nodes". **Not implemented.** There is no sliding-window or line-window chunker anywhere in the repository (verified by `rg -i "chunk"` — the only hits are `retrieval/indexing/chunker.py:20` `chunk_sections(body: str, max_chars: int = 800)`, which is a **Markdown section** splitter for Confluence/RCA documents, plus `database/schema.sql:115` `document_chunks` for the same purpose).

Limits: `code_intelligence/graph/builder.py:11-12` — `MAX_FILE_BYTES = 500 * 1024`, `MAX_SYMBOLS_PER_FILE = 1000`.

### 1.5 Is the index persisted to the database, and keyed to a git SHA? — **NO / NO**

- **Not persisted.** `build_repo_graph` returns an in-memory `RepoGraph` dataclass (`code_intelligence/graph/models.py:25-33`). Nothing writes it to a database. Grepping `database/` for `code_nodes|code_edges|coverage_map|graph_version` returns **zero hits** — the authoritative schema `database/schema.sql` has these tables only: `investigations` (:24), `bug_reports` (:48), `indexed_documents` (:66), `document_chunks` (:115), `source_references` (:137), `code_evidence` (:155), `investigation_hypotheses` (:172), `investigation_plans` (:187), `test_runs` (:209), `webhook_events` (:233), `review_decisions` (:250), `embedding_runs` (:266).
- **No git SHA.** See §2.

The *only* persisted code-intelligence artifacts are `code_evidence` (flat rows: `investigation_id, file_path, symbol, start_line, end_line, reason, commit_sha` — `database/schema.sql:155-165`) and `test_runs` (`database/schema.sql:209-226`). Neither carries a graph version.

---

## 2. PINNED REVISION

### 2.1 Does the sample_repo have a git history? — **Yes, but only ONE commit**

`D:\BugLens\sample_repo\.git` exists (full object store, `refs/heads/master`, `logs/HEAD`).

```
$ git -C D:\BugLens\sample_repo log --oneline
82d6feb buggy-baseline: 12 seeded defects (BL-001 to BL-013)

$ git -C D:\BugLens\sample_repo rev-parse HEAD
82d6febe4081e70436bd38dc43208a2a35d647bc

$ git -C D:\BugLens\sample_repo branch -a
* master

$ git -C D:\BugLens\sample_repo tag -l
(empty)

$ git -C D:\BugLens\sample_repo log --all --oneline
82d6feb buggy-baseline: 12 seeded defects (BL-001 to BL-013)
```

**One commit, one branch, zero tags, zero fix commits.** The commit message itself names 12 defects while the range says BL-001..BL-013 (13) — an internal inconsistency.

**The working tree is DIRTY relative to that SHA.** `git status` reports modified `src/tinyroute/app.py` and `src/tinyroute/blueprints.py`; `git diff --stat` shows `12 insertions(+), 12 deletions(-)` across those two files plus three `.pyc` files.

The dirty diff **applies the BL-001 fix**:
```
diff --git a/src/tinyroute/app.py b/src/tinyroute/app.py
-        # DEFECT (BL-001): Doesn't propagate prefix to blueprint routes
-        if blueprint.url_prefix:
-            # Should combine with app url_prefix but may not
-            pass
...
-            # BUG: Should include combined prefix
-            full_path = self.url_prefix + blueprint.url_prefix + rule
+            if blueprint.url_prefix and rule.startswith(blueprint.url_prefix + "/"):
+                full_path = self.url_prefix + rule
+            else:
+                full_path = self.url_prefix + blueprint.url_prefix + rule
```
and in `blueprints.py`:
```
-    # BUG: We don't propagate prefix to child.routes keys
+    for rule, func in child.routes.items():
+        parent.routes[combined_prefix + rule] = func
```

**Consequence (code-reading, not executed):** with the working tree as it stands on disk, the two BL-001 regression assertions in `sample_repo/tests/test_blueprints.py:20` (`assert result == "/shop/items"`) and `:32` (`assert any("/api/users" in r for r in routes)`) both evaluate true against the fixed code paths (`sample_repo/src/tinyroute/app.py:22-25` + `sample_repo/src/tinyroute/blueprints.py:27-28`). So the "buggy baseline" that the demo depends on is **not what is on disk** — the pinned SHA `82d6feb` is, but the working tree is not. This directly breaks any reproducibility claim.

Note also `MEMBER4_DEV_LOG.md:9` claims "sample_repo/ IMPL_LOG.md added + full folder tracked in parent repo (**.git removed** — no embedded submodule, contents visible in PR)". The `.git` directory **is** present, so the log is out of date with the tree.

### 2.2 Is the SHA actually recorded in the index/DB? — **NO**

- `SAMPLE_REPO_COMMIT_SHA` is **declared but read by nothing**. Full-repo grep for `SAMPLE_REPO_COMMIT_SHA` yields only: `.env.example:86`, `.env:66`, `code_intelligence/README.md:84`, and three plan documents (`docs/superpowers/plans/2026-10-14-...:21`, `docs/superpowers/plans/2026-10-15-...:100,109,124,134,250,268`). **Zero Python reads it.**
- No `git rev-parse` call exists in any `.py` file. Repo-wide grep for `rev-parse` in Python returns only `docs/superpowers/plans/2026-10-15-member4-code-intelligence-implementation.md:282` (a plan line: "Verify commit via `git rev-parse --verify <sha>`").
- The `commit_sha` written to the DB is **client-supplied and not verified**. `backend/app/services/investigation_service.py:370`:
  ```python
  test_runs = [run_tests(repo_root, "pytest tests/test_blueprints.py -q", request.commit_sha or "")]
  ```
  `request.commit_sha` is a free-text field on the API request (`shared/api_contracts/models.py:68` — `commit_sha: str | None = Field(default=None, pattern=COMMIT_SHA_PATTERN)`). It is **never compared to the repo's HEAD**. So `test_runs.commit_sha` records what the *caller claimed*, not what ran.
- `code_evidence.commit_sha` is **hardcoded to the empty string**: `backend/app/repositories/investigation_repository.py:427-428`:
  ```python
  conn.execute("INSERT INTO code_evidence (investigation_id,file_path,symbol,start_line,end_line,reason,commit_sha) VALUES (%s,%s,%s,%s,%s,%s,%s)",
               (investigation_id,item.file_path,item.symbol,item.start_line,item.end_line,item.reason,""))
  ```
- There is **no `graph_version` column anywhere** in `database/schema.sql` (grep: zero hits). `MASTER.md:572` requires `graph_version text NOT NULL,-- git SHA of the indexed tree`.
- `code_intelligence/repository/` contains **only `README.md`** — the planned `repo.py` with `verify_commit(sha)` (`code_intelligence/repository/README.md:5`, `docs/superpowers/plans/2026-10-15-...:251,282`) was never written. So `code_intelligence/repository/README.md:9` ("Verify the pinned commit before analysis; fail clearly if it does not match") is unimplemented.

### 2.3 Is there a staleness check? — **NO**

There is no reindex trigger, no 24-hour staleness floor, no SHA comparison. `MASTER.md:414` ("Build trigger: full reindex after every merge/rebase/pull, plus a 24-hour staleness floor") and `MASTER.md:593` ("`graph_version` makes staleness **detectable** rather than silent") are unimplemented. The only "staleness" concept present is the CLI-contract pin in `code_intelligence/graph/graphify_adapter.py:10` ("The command contract below was verified against ``graphifyy`` 0.9.91"), which is a version comment, not a runtime check.

---

## 3. CHUNKING & RANKING

### 3.1 Structural chunking (AST-based)? — **NO**

There is no AST chunker. `code_intelligence/graph/builder.py` produces a node/edge graph, not chunks. The only chunker in the repo is `retrieval/indexing/chunker.py:20` — `chunk_sections(body: str, max_chars: int = 800)` — a **Markdown-heading section splitter for ingested documents** (Confluence/RCA), not code. `code_intelligence` contains no chunk type at all.

### 3.2 Sliding-window / line-window fallback? — **NO**

No sliding window, no line window. The only fallback is "skip the file and increment `skipped_files`" (`code_intelligence/graph/builder.py:119`).

### 3.3 Personalised PageRank (networkx)? — **NO — not implemented anywhere**

Repo-wide grep for `networkx`, `pagerank`, `personalized` across all non-`.pyc`/non-`.md` files returns **zero Python hits**. Every occurrence is documentation:
- `docs/MASTER.md:700` — "**Personalised PageRank over the file dependency graph** | **FINAL** | Structural prior, blended with semantic score"
- `docs/MASTER.md:654` — "**`networkx personalised PageRank`**, reimplemented | **FINAL** | BSD-3 … ~150 lines"
- `docs/MASTER.md:869` — "Structural ranking | Personalised PageRank (networkx) | **FINAL / ON-GROUND** | High — ~150 lines"
- `docs/TECHNICAL_ARCHITECTURE.md:178` — "| Ranking | networkx personalised PageRank | Structural prior |"
- `BugLens_Complete_Project_Context.md:380` — "Optional graph ranking NetworkX / PageRank Prioritise"

**There is no implementation to quote, no seed selection, and no blend with a semantic score.** `networkx` happens to be importable in the ambient system Python, but is not in `pyproject.toml` and is not imported.

### 3.4 What ranking actually exists (the real thing, in place of PageRank)

Deterministic weighted term overlap. `code_intelligence/symbols/localize.py:29-31`:
```python
_NAME_WEIGHT = 2.0
_FILE_WEIGHT = 1.0
_SNIPPET_WEIGHT = 0.5
```
and `code_intelligence/symbols/localize.py:192-195`:
```python
        score = sum(
            _NAME_WEIGHT if t in name else _FILE_WEIGHT if t in file_path else _SNIPPET_WEIGHT
            for t in matched
        )
```
The sort key (`code_intelligence/symbols/localize.py:219`): `ranked.sort(key=lambda row: (-row[0], -row[1], row[2], row[3], row[4]))` — score desc, file-term-overlap desc, then name/path/line.

### 3.5 Is the ranking actually called from the running pipeline, or only in tests? — **Both.**

- **From the pipeline:** `backend/app/services/investigation_service.py:406-414` `_localize_sample_repo()` → `code_intelligence/localization.py:18-32` `localize()` → `code_intelligence/symbols/localize.py:161-220`. Also `backend/app/services/evidence_service.py:96-109` `localize()`.
- **From tests:** `code_intelligence/tests/test_localize.py`, `test_localization_seam.py`, `test_graph_tools.py`.

The **PageRank** ranking, however, exists **only in documents** — it is called from neither pipeline nor tests, because it does not exist.

---

## 4. LOCALISATION

### 4.1 What does localisation return?

Two layers.

**Public seam — `code_intelligence/localization.py:18-32`:**
```python
def localize(
    request: InvestigationCreateRequest, matches: list[HistoryMatch]
) -> list[CodeLocation]:
    """Rank indexed symbols against a bug report, or return ``[]``."""
    repo_path = os.environ.get("SAMPLE_REPO_PATH")
    if not repo_path or not os.path.isdir(repo_path):
        return []
    try:
        from code_intelligence.symbols.localize import localize as _localize
        return list(_localize(request, history=matches, repo_path=repo_path))
    except Exception:
        logger.exception("Code localization failed; continuing without locations.")
        return []
```
Repo path comes **only** from `SAMPLE_REPO_PATH`; unset/non-dir → `[]`; any exception → `[]` (logged, never raised).

**Core — `code_intelligence/symbols/localize.py:161-220`:** returns `list[CodeLocation]`.

### 4.2 Fields returned

`CodeLocation` (`shared/api_contracts/models.py:172-177`):
```python
class CodeLocation(BaseModel):
    file_path: str
    symbol: str | None = None
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    reason: str = ""
```

| Field | Present? | Evidence |
|---|---|---|
| `file_path` | Yes | `code_intelligence/symbols/localize.py:211` |
| `symbol` (function/class name) | Yes | `code_intelligence/symbols/localize.py:212` |
| `start_line` / `end_line` | Yes | `code_intelligence/symbols/localize.py:213-214` (from AST `lineno`/`end_lineno`) |
| `reason` (provenance string) | Yes | `code_intelligence/symbols/localize.py:215` |
| **`confidence`** | **NO** | No `confidence` field on `CodeLocation`; the score is used only for ordering and is **discarded** — the returned object carries no numeric score. |
| **`evidence_id`** | **NO** | Repo-wide grep for `evidence_id` in `.py` files returns **zero hits**. `MASTER.md:609` requires `evidence_id → chunk / issue key / commit sha / coverage run`. |

So: **file + line + symbol references — yes. Confidence — no. Evidence ids — no.**

### 4.3 How are candidates ranked?

1. Tokenise bug title + description + repro_steps + stack_trace (`code_intelligence/symbols/localize.py:114-119`), lowercase alphanumeric, `len >= MIN_TERM_LEN (3)` (`code_intelligence/symbols/localize.py:25`), minus a 68-word hardcoded English `STOPWORDS` frozenset (`code_intelligence/symbols/localize.py:33-102`).
2. For each symbol, a term matches if it appears in the symbol name, the file path, or the symbol's source snippet (`code_intelligence/symbols/localize.py:191`).
3. Score = 2.0/name + 1.0/path + 0.5/snippet (`code_intelligence/symbols/localize.py:192-195`).
4. Candidates with `score < OVERLAP_THRESHOLD (1.0)` are dropped → `[]` if none (`code_intelligence/symbols/localize.py:196-197`, `:180-181`).
5. History `affected_files` add a flat `HISTORY_BOOST = 0.5` (`code_intelligence/symbols/localize.py:28`, `:205`) — ranking only, never creates a candidate.
6. Sort by `(-score, -file_overlap, name, file_path, start_line)` (`code_intelligence/symbols/localize.py:219`); truncate to `MAX_CANDIDATES = 5` (`code_intelligence/symbols/localize.py:26`, `:220`).

The `reason` string is honest about the epistemic status (`code_intelligence/symbols/localize.py:200-202`):
```python
        reason = "matched terms: " + ", ".join(sorted(matched))
        if hint:
            reason += "; history hint; not proof"
```

### 4.4 Is the LLM involved in naming the file/function? — **NO. Fully deterministic.**

- `code_intelligence/symbols/localize.py:1` — docstring: "Deterministic bug-to-symbol localization (stdlib only, no LLM, no network)."
- `code_intelligence/symbols/README.md:9` — "Rules: - Deterministic — no LLM here."
- The LLM layer only *consumes* the locations. `ai/prompts/planner_prompt.py:56-65` passes `code_locations` into the prompt as read-only data inside `<untrusted_data>`; the response schema (`ai/prompts/planner_prompt.py:20-22`) is `{"facts", "hypotheses", "steps", "unknowns"}` — **there is no field in which the LLM could return a file/function**, so it cannot rename one.
- `MASTER.md:455` says "Localise | System | hybrid retrieval ∧ PageRank prior; **LLM names file + function**". The *naming* half of that row is **not implemented** — the LLM never names a file or function; the deterministic scorer does.

---

## 5. TEST EXECUTION — CRITICAL

### 5.1 What exactly is the allow-list?

Defined in `code_intelligence/test_runner/allowlist.py`. It is a **pytest command-shape validator**, not a set of permitted executables.

- **Permitted argv[0]:** exactly `"pytest"` — `code_intelligence/test_runner/allowlist.py:111-112`:
  ```python
      if tokens[0] != "pytest":
          return False, "Command must start with 'pytest'"
  ```
- **Permitted flags** (`code_intelligence/test_runner/allowlist.py:12-24`):
  ```python
  _ALLOWED_FLAGS = {
      "-v", "--verbose",
      "-q", "--quiet",
      "-x", "--exitfirst",
      "--tb", "--tb=short", "--tb=long", "--tb=line", "--tb=native", "--tb=auto",
      "-k", "--keyword",
      "--collect-only",
      "--maxfail", "--maxfail=",
      "--strict", "--strict-markers",
      "-r", "--report",
      "--durations", "--durations=",
      "--no-header", "--no-summary",
  }
  ```
  A token also passes if it starts with any `flag.endswith("=")` entry (`code_intelligence/test_runner/allowlist.py:47-50`), so `--maxfail=5` is accepted.
- **Explicitly rejected flags** (`code_intelligence/test_runner/allowlist.py:27-30`): `--import`, `--exec`, `--setup-plan`, `--pythonw` (and `=`-forms).
- **Rejected shell metacharacters** (`code_intelligence/test_runner/allowlist.py:33`): `re.compile(r"[;&|`$><`]")`.
- **Rejected path forms** (`code_intelligence/test_runner/allowlist.py:36-39, 69-85`): absolute paths (Windows `C:\` or POSIX `/`), `..` traversal, `~` home expansion.
- **Path arguments:** any relative path is accepted (`code_intelligence/test_runner/allowlist.py:85` — `return True, ""`), including `tests/`, `sample_repo/tests/`, etc. There is **no restriction that the path be inside `sample_repo/`** despite the module README claiming "must be a permitted `pytest` invocation inside the repo" (`code_intelligence/test_runner/README.md:6`).

### 5.2 How is the subprocess invoked?

```python
# code_intelligence/test_runner/runner.py:47-63
    tokens = command.split()
    root = Path(repo_root).resolve()
    if not root.is_dir() or not (root / "tests" / "test_blueprints.py").is_file():
        raise ValueError("Configured sample repository is unavailable")
    started = datetime.now(UTC)
    timer = time.monotonic()
    try:
        env = os.environ.copy()
        # pytest >=9 with -q suppresses the final summary line on all-pass
        # runs ("2 passed in 0.01s" never printed), leaving counts unparsable.
        # PYTEST_ADDOPTS is processed before CLI args, so one -v here nets the
        # -q out to default verbosity, which always prints the summary.
        env["PYTEST_ADDOPTS"] = "-v -p no:cacheprovider"
        result = subprocess.run([sys.executable, "-m", *tokens], cwd=root, capture_output=True, text=True,
            timeout=min(60, max(1, int(os.getenv("TEST_TIMEOUT_SECONDS", "60")))), check=False, env=env)
        out = result.stdout[-20000:]
        err = result.stderr[-20000:]
```

| Property | Value | Evidence |
|---|---|---|
| `shell=` | **Not passed → `shell=False`** (default). No shell is spawned. | `code_intelligence/test_runner/runner.py:60-61` |
| Executable | `sys.executable -m pytest` (the *current interpreter*, never `pytest` on PATH) | `code_intelligence/test_runner/runner.py:60` |
| `cwd` | `root` = `Path(repo_root).resolve()` | `code_intelligence/test_runner/runner.py:48`, `:60` |
| Timeout | `min(60, max(1, int(os.getenv("TEST_TIMEOUT_SECONDS", "60"))))` → **capped at 60 s** | `code_intelligence/test_runner/runner.py:61`; `.env:67` `TEST_TIMEOUT_SECONDS=60` |
| `env` | **`os.environ.copy()` — the FULL backend environment**, then `PYTEST_ADDOPTS` overridden | `code_intelligence/test_runner/runner.py:54`, `:59` |
| `capture_output` / `text` | True | `code_intelligence/test_runner/runner.py:60` |
| `check` | `False` (exit code inspected manually) | `code_intelligence/test_runner/runner.py:61` |

**Hard-wired repo gate:** `code_intelligence/test_runner/runner.py:49-50` raises `ValueError("Configured sample repository is unavailable")` unless `tests/test_blueprints.py` exists under the repo root. The runner therefore **only works against a repo containing that exact BL-001 file**; a different repository is rejected outright.

### 5.3 What is captured? What exact fields are returned?

Returned type is the shared `TestRun` (`shared/api_contracts/models.py:207-220`):
```python
class TestRun(BaseModel):
    command: str
    commit_sha: str
    outcome: TestOutcome = TestOutcome.NOT_RUN
    exit_code: int | None = None
    passed: int | None = Field(default=None, ge=0)
    failed: int | None = Field(default=None, ge=0)
    skipped: int | None = Field(default=None, ge=0)
    duration_ms: int | None = Field(default=None, ge=0)
    stdout: str | None = None
    stderr: str | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
```

Populated on the success/failure path (`code_intelligence/test_runner/runner.py:65-68`):
```python
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.PASSED if result.returncode == 0 else TestOutcome.FAILED,
            exit_code=result.returncode, passed=parsed,
            failed=failed_n, skipped=skipped_n,
            duration_ms=int((time.monotonic()-timer)*1000), stdout=out, stderr=err, started_at=started, finished_at=datetime.now(UTC))
```

Captured: command string, commit_sha (echoed, not verified), outcome, exit code, passed/failed/skipped counts, duration in ms, stdout (last 20 000 chars), stderr (last 20 000 chars), started_at/finished_at (UTC), error.

Counts come from `_parse_pytest_summary` (`code_intelligence/test_runner/runner.py:17-38`), a regex over the pytest summary line:
```python
    summary = re.search(r"\d+(?: failed| passed)[^\n]*in [\d.]+s", stdout)
    ...
    p = int(passed.group(1)) if passed else 0
    f = int(failed.group(1)) if failed else 0
    s = int(skipped.group(1)) if skipped else 0
```
No summary line → `(None, None, None)` (all three counts `None`).

**Not captured:** per-test-case node IDs (the `failing_tests` array exists in the *sample* evidence report `sample_repo/reports/sample_evidence_report.json:31` but the runner never produces it), no coverage, no `timed_out` boolean, no PID, no exit-signal, no environment snapshot, no git SHA of the tree that ran.

### 5.4 How are timeouts distinguished from failures? From missing dependencies? From sandbox errors?

**Classification code, quoted verbatim** (`code_intelligence/test_runner/runner.py:42-46, 65-72`):

```python
    allowed, reason = validate_test_command(command)
    if not allowed:
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.INCONCLUSIVE,
            error=f"Command not allowed by allowlist: {reason}",
            started_at=datetime.now(UTC), finished_at=datetime.now(UTC))
```
```python
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.PASSED if result.returncode == 0 else TestOutcome.FAILED,
            exit_code=result.returncode, passed=parsed,
            failed=failed_n, skipped=skipped_n,
            duration_ms=int((time.monotonic()-timer)*1000), stdout=out, stderr=err, started_at=started, finished_at=datetime.now(UTC))
    except subprocess.TimeoutExpired as exc:
        return TestRun(command=command, commit_sha=commit_sha, outcome=TestOutcome.INCONCLUSIVE,
            duration_ms=int((time.monotonic()-timer)*1000), stdout=str(exc.stdout or "")[-20000:], stderr=str(exc.stderr or "")[-20000:],
            error="Test command timed out.", started_at=started, finished_at=datetime.now(UTC))
```

| Condition | Outcome | Distinguishable? |
|---|---|---|
| Command rejected by allow-list | `INCONCLUSIVE`, `error="Command not allowed by allowlist: <reason>"` | **Yes** (distinct error string) |
| `returncode == 0` | `PASSED` | Yes |
| `returncode != 0` | `FAILED` | **Only the exit code.** A collection error (pytest exit 2), "no tests collected" (exit 5), and a real assertion failure (exit 1) are **all** `FAILED`. The plan explicitly required otherwise — `docs/superpowers/plans/2026-10-15-member4-code-intelligence-implementation.md:155`: "Map exit code: 0=PASSED, 1=FAILED, 2=INCONCLUSIVE (collection error), 5=INCONCLUSIVE (no tests)." **Not implemented.** |
| Timeout | `INCONCLUSIVE`, `error="Test command timed out."` | **Yes**, but `exit_code` is left `None` and there is **no `timed_out` boolean** — MASTER.md's `sandbox_runs.timed_out bool NOT NULL` (`:587`) has no counterpart. |
| **Missing dependency** (e.g. pytest not installed, import error in the repo) | Falls into the generic `returncode != 0` branch → **`FAILED`**, indistinguishable from a genuine assertion failure | **NO** — this is the key gap: a broken environment is reported as a *test failure*. |
| **Sandbox error** | No sandbox exists, so there is no such classification. | **N/A** |

The `TestOutcome` enum has exactly four members (`shared/enums/status.py:36-40`): `PASSED`, `FAILED`, `NOT_RUN`, `INCONCLUSIVE`. There is no `TIMEOUT`, `ERROR`, `COLLECTION_ERROR`, or `MISSING_DEPENDENCY`.

**Uncaught exceptions:** the `try` block only catches `subprocess.TimeoutExpired` (`code_intelligence/test_runner/runner.py:69`). Any other exception (e.g. `OSError`, `FileNotFoundError` if `sys.executable` is missing) propagates out of `run_tests`; the caller converts it to `INCONCLUSIVE` (`backend/app/services/investigation_service.py:371-375`).

### 5.5 Does it record the repo SHA and the exact command in a persisted record? Which table?

- **Exact command: YES.** `test_runs.command text NOT NULL` (`database/schema.sql:212`); persisted by `backend/app/repositories/investigation_repository.py:436-442`.
- **Repo SHA: NO.** `test_runs.commit_sha text NOT NULL` (`database/schema.sql:213`) is populated from `run.commit_sha`, which is the **caller-supplied** value — `backend/app/services/investigation_service.py:370` passes `request.commit_sha or ""` (the API request field, `shared/api_contracts/models.py:68`). The actual `git rev-parse HEAD` of the tree that executed is **never captured**. The field can legitimately be `""` (empty string, still `NOT NULL`-satisfied).
- Table: **`test_runs`** (`database/schema.sql:209-226`), one row per run, with `investigation_id` FK.
- MASTER.md's `sandbox_runs` table (`docs/MASTER.md:583-590`: `run_id, task_id, repo, repo_sha, image, cmd, exit_code, timed_out, stdout_tail, coverage_delta, started_at, finished_at`) — "the audit trail proving what actually executed" — **does not exist** in `database/schema.sql`.

### 5.6 Baseline-vs-candidate comparison (fail-before/pass-after)? — **NO**

Repo-wide grep for `fail.before|pass.after|baseline|candidate` in `code_intelligence/`, `backend/`, `ai/` finds **no** fail-before/pass-after comparison logic. The runner has no notion of a "baseline" run versus a "candidate" run: it takes one `repo_root` and one command. `MASTER.md:460` ("Observe | Deterministic | exit code, stdout, coverage delta, fail-before/pass-after") and `MASTER.md:794` ("Fail-before/pass-after is measured, not asserted") are **unimplemented**.

The only fail-before/pass-after artefact in the repo is a **hand-written static JSON file**, not produced by any code path: `sample_repo/reports/sample_evidence_report.json:25-31` records `"command": "pytest tests/test_blueprints.py::TestNestedBlueprintPrefix -v"`, `"stdout": "assert None == '/shop/items' ... FAILED"`, `"exit_code": 1`, `"test_counts": {"passed": 10, "failed": 2}` and a `failing_tests` array. These values are **hand-authored** (the stdout string is a one-line paraphrase, not a real capture).

### 5.7 Coverage collection? — **NO**

No `--cov`, no `coverage` invocation, no `coverage.xml` parsing. See §6.

### 5.8 SECURITY POSTURE — **no isolation whatsoever**

**Answer: the executed code runs as the current user, in the current process tree, with the full backend environment and no network restriction. There is no container, no chroot, no user switch, no resource limit.**

Evidence, point by point:

1. **No sandbox container exists.** `docker/README.md` lists `sandbox.Dockerfile` and `sandbox-entrypoint.sh` as **"(planned)"** — and `Get-ChildItem docker -Recurse -File` returns only `backend.Dockerfile`, `frontend.Dockerfile`, `frontend.prod.Dockerfile`, `nginx-frontend.conf`, `README.md`. **Neither sandbox file exists.**
2. **`docker-compose.yml:16-17` asserts a sandbox that does not exist:**
   ```
   # NOTE: the test sandbox is a separate, isolated container and is
   # NOT part of these compose files (see code_intelligence/README.md).
   ```
   And `code_intelligence/README.md:83` claims "Infra: Docker sandbox for controlled execution."
3. **In Docker, the tests run inside the backend container itself.** `docker-compose.yml:99-111` bind-mounts `./sample_repo:/app/sample_repo:ro` and `SAMPLE_REPO_PATH: /app/sample_repo` (`:67`); the backend image (`docker/backend.Dockerfile`) has **no `USER` directive**, so the container runs as **root**, and `run_tests` invokes `sys.executable -m pytest` — i.e. pytest runs *inside the backend container*, with the backend's `OPENROUTER_API_KEY`, `JIRA_API_TOKEN`, `CONFLUENCE_API_TOKEN`, `GITHUB_TOKEN`, `DATABASE_URL` in its environment (all present in `.env`).
4. **The full parent environment is inherited.** `code_intelligence/test_runner/runner.py:54` — `env = os.environ.copy()`. Only `PYTEST_ADDOPTS` is overridden (`:59`). `PYTEST_PLUGINS`, `PYTHONPATH`, `PYTHONSTARTUP`, `PYTHONHOME` and every secret are inherited unchanged. **Any code in the repository under test (a `conftest.py`, a pytest plugin, a test module) can read every backend secret and exfiltrate it over the network.**
5. **No network restriction.** The runner sets no proxy, no firewall, no DNS block. `SANDBOX_NETWORK=none` exists in `.env:70` / `.env.example:90` but is **read by nothing** (grep for `SANDBOX_NETWORK` finds only `.env`/`.env.example`).
6. **No resource limits.** `SANDBOX_MEMORY_LIMIT=512m` / `SANDBOX_CPU_LIMIT=1.0` (`.env:71-72`) are **read by nothing**. The only limit is the 60-second wall clock (`code_intelligence/test_runner/runner.py:61`), and on timeout `subprocess.run` kills only the direct child — **grandchild processes are not killed** (no process-group/job-object handling).
7. **No user switch, no chroot, no read-only filesystem for the executed code.** The only read-only guarantee is the Docker bind mount of `sample_repo` (`docker-compose.yml:111`), which does not stop execution, only modification. (Note: on a read-only mount, pytest's `__pycache__` writes fail silently — `PYTEST_ADDOPTS` already disables `.pytest_cache` via `-p no:cacheprovider`.)
8. **The allow-list is a *command-shape* filter, not a sandbox.** It constrains argv to `pytest` + a fixed flag set + relative paths (`code_intelligence/test_runner/allowlist.py:88-143`). Because `shell=False` (`code_intelligence/test_runner/runner.py:60`) it is not vulnerable to shell injection — but it does nothing about what the pytest process then does: `python -m pytest` executes every `conftest.py` under the rootdir and loads every installed pytest plugin **entry point**, with full process privileges.
9. **The runner's own guard is a path check, not a security boundary.** `code_intelligence/test_runner/runner.py:49-50` merely asserts `tests/test_blueprints.py` exists.
10. **The project's own README already flags the gap:** `code_intelligence/test_runner/README.md:13` — "Docker is convenience isolation, not a full security boundary (documented limitation)." The demo's actual posture is weaker than even that, because no Docker is used for test execution at all.

**Net security posture:** a malicious or compromised repository under analysis gets **arbitrary code execution as the BugLens service account (root in Docker), with the full credential set of that account and unrestricted outbound network.** This is only acceptable because the demo fixture is trusted and self-authored; it must not be described as "controlled execution" or "sandboxed" in any demo script.

---

## 6. COVERAGE — **MISSING (no code, no dependency, no table)**

### 6.1 Is coverage measurement implemented anywhere? — **NO**

Repo-wide search (`rg -i "coverage"` over all non-`.pyc` files, excluding `.md` docs and `.csv` seed data) yields only:
- `frontend/eslint.config.js:8` — `{ ignores: ['dist', 'node_modules', 'coverage'] }` (ESLint ignore list).
- `database/seeds/seed_minimal.csv:1090-1092` — `codacy-coverage 1.3.11` and `coverage 4.5.3` as *seed corpus package-list text* (data, not a dependency).
- `database/seeds/seed_minimal.csv:1526-1550` — `pytest-dev__pytest-5692` "Hostname and timestamp properties in generated JUnit XML reports" (a *bug record* about pytest, i.e. retrieval corpus data).

**Zero Python source lines in `code_intelligence/`, `backend/`, `ai/`, `retrieval/` or `shared/` mention coverage, `--cov`, `pytest-cov`, `coverage_map`, `junit`, `lcov`, or `coverage`.**

### 6.2 Is `pytest-cov` or `coverage` a dependency? — **NO**

`pyproject.toml:11-45` — `dependencies = [fastapi, uvicorn, pydantic, pydantic-settings, httpx]`; extras `db` (`psycopg`, `pgvector`), `ml` (`sentence-transformers`, `numpy`), `ai` (`langgraph`), `dev` (`pytest`, `pytest-asyncio`, `ruff`, `mypy`, `pyyaml`, `pyarrow`). **Neither `pytest-cov` nor `coverage` appears.**

Both happen to be importable in the ambient system Python (`coverage` and `pytest_cov` found in `C:\Users\LTB2832\AppData\Local\Programs\Python\Python311\Lib\site-packages`), but they are **ambient, not declared**, and **not used**.

`docker/backend.Dockerfile:37` installs `"pytest>=8.0"` — **not** `pytest-cov`.

### 6.3 Is there a `coverage_map` table? — **NO**

`database/schema.sql` table list (verified by grep `CREATE TABLE`): `investigations` (:24), `bug_reports` (:48), `indexed_documents` (:66), `document_chunks` (:115), `source_references` (:137), `code_evidence` (:155), `investigation_hypotheses` (:172), `investigation_plans` (:187), `test_runs` (:209), `webhook_events` (:233), `review_decisions` (:250), `embedding_runs` (:266). **No `coverage_map`, no `code_nodes`, no `code_edges`, no `sandbox_runs`.**

`docs/MASTER.md:577-582` defines `coverage_map`; `docs/TECHNICAL_ARCHITECTURE.md:383-386` defines it too. **Neither is in the authoritative schema.**

### 6.4 Missing-regression-test detection (`none`/`partial`/`covered`)? — **NO**

`MASTER.md:457` and `MASTER.md:791` describe this as "the flagship capability". There is **no implementation**: no code compares a fix commit's touched test files against changed lines, no `none`/`partial`/`covered` classifier exists anywhere in the codebase.

### 6.5 Other coverage-adjacent gaps

- `MASTER.md:790` — "**Coverage measurement** … **The first Plane-B build item**". It is the first item and it is the one **not built**.
- `MASTER.md:53-54` — "Removing the coverage-feedback loop from the best test-generation system costs **26.3 points** of coverage, 60.3% → 34.0%". That whole feedback loop is absent.
- `MASTER.md:105` — "test scoping" — also absent.
- No `.coverage`, `coverage.xml`, `coverage.json`, `junit*.xml` or `*.lcov` artifact exists anywhere on disk (verified by recursive file search).

---

## 7. GRAPHIFY

### 7.1 Is Graphify genuinely integrated? — **YES, as a real subprocess call**

`code_intelligence/graph/graphify_adapter.py` is a real adapter, not a stub.

**Two-step CLI contract** (`code_intelligence/graph/graphify_adapter.py:104-128`):
```python
        steps = [
            (
                "extract",
                [
                    "graphify",
                    "extract",
                    str(repo_path),
                    "--code-only",  # local AST only: no API key, no LLM
                    "--no-cluster",  # clustering happens in the dedicated step
                    "--out",
                    str(output_dir),
                ],
                EXTRACT_TIMEOUT_SECONDS,
            ),
            (
                "cluster-only",
                [
                    "graphify",
                    "cluster-only",
                    str(output_dir),
                    "--no-label",  # deterministic, and never spends LLM quota
                ],
                CLUSTER_TIMEOUT_SECONDS,
            ),
        ]
```
Subprocess invocation (`code_intelligence/graph/graphify_adapter.py:70-73`): `subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)` — `shell=False` default, no user/env overrides.

**Three artifacts verified present** (`code_intelligence/graph/graphify_adapter.py:135-150`): `graph.json`, `GRAPH_REPORT.md`, `graph.html`; a missing artifact is a hard failure, not a null path.

**Availability check** (`code_intelligence/graph/graphify_adapter.py:54-56`): `shutil.which("graphify") is not None`; not installed → `GraphifyResult(success=False, error="Graphify-Labs not installed. Install with: pip install graphifyy")` (`code_intelligence/graph/graphify_adapter.py:191-195`).

**In the Docker image** (`docker/backend.Dockerfile:44`): `RUN pip install --no-cache-dir "graphifyy>=0.9.91,<0.10"`.

**On the laptop used for this audit, the `graphify` CLI is NOT on PATH** (`Get-Command graphify` → empty), so the real-CLI path degrades to the built-in renderer.

### 7.2 Is it offline/deterministic? — **YES, by explicit design**

`code_intelligence/graph/graphify_adapter.py:14-20`:
```
``--no-label`` is deliberate. Without it, ``cluster-only`` calls
``generate_community_labels``, which consults ``GEMINI_API_KEY``/``OPENAI_API_KEY``/
``ANTHROPIC_API_KEY``/``DEEPSEEK_API_KEY``/``MOONSHOT_API_KEY``/``OLLAMA_API_KEY``
and will spend real quota if any is present. With it, the whole pipeline is
offline and deterministic — ``--code-only`` extraction is local AST only — which
is what a demo needs. The cost is community names reading ``Community 0``
instead of a hub-derived name; the visualization is unaffected.
```

### 7.3 Are the two MASTER.md gaps filled?

`docs/MASTER.md:725-729` names them: "**Two gaps must be filled:** (1) no native test-to-code edges …; (2) no git SHA recording — wrap indexing to capture `git rev-parse HEAD`."

| Gap | Filled? | Evidence |
|---|---|---|
| (1) native test-to-code edges | **NO** | No test node kind exists (`code_intelligence/graph/models.py:11` — `Literal["file","class","function"]`); no `covers` edge type (`code_intelligence/graph/models.py:20` — `Literal["defines","imports","calls"]`); no post-processing step builds test→code edges. `GraphEdge.kind="calls"` is declared but **never emitted** — `code_intelligence/graph/builder.py:135` emits only `"defines"` and `:148` only `"imports"`. |
| (2) git SHA recording | **NO** | See §2.2. `git rev-parse` appears in no Python file. |

### 7.4 Is there blast-radius / change-impact traversal? — **NO**

- The graph is only ever *rendered*. `backend/app/services/graphify_render.py` has functions `safe_json_script` (:28), `graph_stats` (:36), `truncate_graph` (:48), `_positions` (:128), `_ast_tree_html` (:159), `render_graphify_html` (:178). **There is no traversal function** (no BFS/DFS, no reverse-dependency walk).
- `docs/TECHNICAL_ARCHITECTURE.md:234` — "**Traverse**: Query `code_edges` for reverse dependencies" — the table does not exist.
- `docs/MASTER.md:722-729` positions Graphify as "CONDITIONAL for change-impact / blast-radius analysis" — that analysis is not built.
- MASTER.md's own limit table (`docs/MASTER.md:433`) says "1 hop maximum; ≥2 hops measured **harmful**" — moot, since zero hops are computed.

### 7.5 Does it produce `observed_graphify` provenance? — **NO**

- `observed_graphify` appears in exactly one place in the whole repository: `docs/TECHNICAL_ARCHITECTURE.md:233` — "Insert into PostgreSQL with `graph_version` = git SHA, `source` = `observed_graphify`", and `docs/TECHNICAL_ARCHITECTURE.md:458` (the `source` column enumeration). **There is no `code_edges` table to hold a `source` column**, so the value is not produced anywhere in code.
- What *is* produced is a **renderer-origin marker** (a different concept, and an honest one): `backend/app/services/investigation_service.py:499-503` `_write_graph_source(target_dir, origin, note)` writes `graphify-source.json` with `{"origin": "graphify-labs"|"buglens", "note": ...}` (`backend/app/services/investigation_service.py:570`, `:580`). The docstring at `:544-550` states the intent: "a page must never be presented as Graphify output when it is not." This marker is honest but it is *renderer provenance*, not *edge provenance*.
- The Graphify JSON is parsed only by `load_graphify_json` (`code_intelligence/graph/graphify_adapter.py:204-210`) which returns a raw `dict` — **nothing consumes it**. Grep shows `load_graphify_json` is exported (`code_intelligence/graph/__init__.py:3`) and used nowhere else.

### 7.6 Is there a `code_nodes` / `code_edges` table in `database/schema.sql`? — **NO**

Verified: `rg "code_nodes|code_edges|coverage_map|graph_version" database/` → **zero hits**. See §6.3 for the full table list. The `code_edges` table is specified at `docs/MASTER.md:567-576` and `docs/TECHNICAL_ARCHITECTURE.md:446`.

**What Graphify's output is actually used for:** the report embeds `graph.html` in an iframe. `backend/app/services/investigation_service.py:568-581` prefers the real Graphify page; on failure it falls back to `_render_builtin_graph` (`:427-...`), which uses `build_repo_graph` + `graphify_render.py` and writes a `buglens.repo-graph.v1` JSON payload (`backend/app/services/investigation_service.py:445-459`). The graph is a **visualisation**, never a data source for localisation, ranking, or evidence.

---

## 8. EVIDENCE EXTRACTION

### 8.1 What evidence records are produced?

`code_intelligence/evidence/extract.py:66-110` — `extract_evidence(code_locations, test_runs, bug_request, history_matches) -> CodeEvidence`.

`CodeEvidence` (`shared/api_contracts/models.py:223-229`):
```python
class CodeEvidence(BaseModel):
    """Structured code evidence for investigation reports."""
    code_locations: list[CodeLocation] = Field(default_factory=list)
    test_runs: list[TestRun] = Field(default_factory=list)
    history_matches: list[HistoryMatch] = Field(default_factory=list)
    summary: str = ""
```

| MASTER.md-required field | Present? | Evidence |
|---|---|---|
| `file` | Yes | `CodeLocation.file_path` (`shared/api_contracts/models.py:173`) |
| `line` | Yes | `start_line`/`end_line` (`:175-176`) |
| `symbol` | Yes | `:174` |
| **`sha`** | **NO** | `CodeLocation` has no sha field; `code_evidence.commit_sha` is written as `""` (`backend/app/repositories/investigation_repository.py:428`) |
| **`commit`** | **NO** | Same as above. `TestRun.commit_sha` exists but is the *caller-claimed* SHA, not the SHA of the analysed tree (§5.5). |
| **`evidence_id`** | **NO** | Repo-wide grep for `evidence_id` in `.py` files → **zero hits**. `MASTER.md:609` requires "`evidence_id` → chunk / issue key / commit sha / coverage run". |

### 8.2 Can a user/agent trace a claim back to a source?

**Partially — file+line+symbol only.** A `CodeLocation` names a file, a symbol, and a line range, and carries a `reason` string ("matched terms: blueprint, register_blueprint; history hint; not proof"). That is a *human-readable* pointer into the working tree, **not** a content-addressed citation: there is no SHA-256 of the cited snippet, no commit SHA, no evidence id, no way to detect that the file changed between the investigation and the reader clicking through.

The `reason` string is the only provenance, and it is honest about its own weakness (`code_intelligence/symbols/localize.py:200-202`).

### 8.3 Is `extract_evidence` actually used? — **NO. It is dead code in the pipeline.**

Grep for `extract_evidence` across all `.py` files returns hits **only** in `code_intelligence/evidence/extract.py` (definition) and `code_intelligence/tests/test_evidence.py` (its own tests). **No production caller.**

The pipeline persists locations and test runs **separately and directly**, bypassing `extract_evidence`:
- `backend/app/services/investigation_service.py:379` — `repository.save_test_runs(investigation_id, test_runs)`
- `backend/app/repositories/investigation_repository.py:423-429` — `save_code_locations` inserts into `code_evidence` directly.

So the report's `CodeEvidence` object (and its `summary` string) is **never produced at runtime**. The summary-building code (`_summarize_locations`, `_summarize_tests`, `_summarize_history`) is exercised only by tests.

---

## 9. SAMPLE REPO — full inventory

### 9.1 Structure (`Get-ChildItem -Recurse -Force`)

```
D:\BugLens\sample_repo\
├── .git\                      (1 commit; see §2.1)
├── .pytest_cache\             (STALE — see §9.6)
├── DESIGN_PLAN.md             4009 bytes
├── IMPL_LOG.md                 953 bytes
├── README.md                  1643 bytes
├── pyproject.toml              481 bytes
├── inputs\
│   ├── history\                *** EMPTY — 0 files ***
│   └── issues\                 *** EMPTY — 0 files ***
├── reports\
│   ├── evidence_report.schema.json   1182 bytes
│   └── sample_evidence_report.json   1554 bytes
├── scripts\                    *** EMPTY — 0 files ***
├── src\tinyroute\
│   ├── __init__.py    9 lines /  315 bytes
│   ├── app.py        37 lines / 1410 bytes
│   ├── blueprints.py 29 lines /  988 bytes
│   ├── config.py     20 lines /  714 bytes
│   ├── context.py    26 lines /  825 bytes
│   ├── errors.py     20 lines /  724 bytes
│   ├── handlers.py   23 lines /  899 bytes
│   ├── responses.py  10 lines /  296 bytes
│   ├── routing.py    33 lines / 1066 bytes
│   └── views.py      28 lines /  727 bytes
└── tests\
    ├── test_blueprints.py  32 lines
    ├── test_config.py      16 lines
    ├── test_context.py     11 lines
    ├── test_errors.py      24 lines
    ├── test_requests.py    11 lines
    ├── test_routing.py     18 lines
    ├── test_unaffected.py  13 lines
    └── test_views.py       24 lines
```

### 9.2 Source files and their LOC

**10 Python files, 235 lines total** (including docstrings/comments/blank lines). Non-blank, non-comment LOC is materially smaller — several files are 60–70 % comments.

| File | Lines | Bytes |
|---|---|---|
| `src/tinyroute/app.py` | 37 | 1410 |
| `src/tinyroute/blueprints.py` | 29 | 988 |
| `src/tinyroute/config.py` | 20 | 714 |
| `src/tinyroute/context.py` | 26 | 825 |
| `src/tinyroute/errors.py` | 20 | 724 |
| `src/tinyroute/handlers.py` | 23 | 899 |
| `src/tinyroute/responses.py` | 10 | 296 |
| `src/tinyroute/routing.py` | 33 | 1066 |
| `src/tinyroute/views.py` | 28 | 727 |
| `src/tinyroute/__init__.py` | 9 | 315 |
| **Total** | **235** | **8006** |

`sample_repo/pyproject.toml:8` — `description = "Small synthetic routing framework for BugLens benchmark."`; `:10` — `dependencies = []`.

### 9.3 Test files and count of test functions

**8 test files, 149 lines, 13 test functions** (counted by `^\s*def test_`):

| File | Lines | Test functions |
|---|---|---|
| `tests/test_blueprints.py` | 32 | 2 |
| `tests/test_config.py` | 16 | 1 |
| `tests/test_context.py` | 11 | 1 |
| `tests/test_errors.py` | 24 | 2 |
| `tests/test_requests.py` | 11 | 1 |
| `tests/test_routing.py` | 18 | 2 |
| `tests/test_unaffected.py` | 13 | 2 |
| `tests/test_views.py` | 24 | 2 |
| **Total** | **149** | **13** |

### 9.4 Number of historical issues in `inputs/issues` — **ZERO**

`inputs/issues/` is an **empty directory** (0 files). Same for `inputs/history/` (0 files).

Both are referenced by `sample_repo/README.md:13` as containing `inputs/history/historical_records.jsonl` and `inputs/source_manifest.json` — **neither file exists**. `sample_repo/README.md:35` also references `reports/baseline_commit.md` (absent) and `sample_repo/README.md:38` references `scripts/verify_fix.py` (absent — `scripts/` is empty).

### 9.5 Number of git commits in `inputs/history` — **N/A (not a git dir)**

`inputs/history/` contains **no git repository and no files**. The only git history in `sample_repo` is the repo's own `.git` with **exactly 1 commit** (`82d6feb buggy-baseline: 12 seeded defects (BL-001 to BL-013)`), 1 branch (`master`), 0 tags. See §2.1.

### 9.6 What is in `reports/` — 2 files, both hand-authored

**`reports/evidence_report.schema.json`** (1182 bytes) — a prose requirements checklist (not a JSON Schema despite the name and `.json` extension). Lines 8–26 enumerate required fields: `issue_id`, `symptom`, `historical_matches`, `source_repo`, `source_commit`, `file_path`, `symbol`, `start_line`, `end_line`, `root_cause`, `command`, `stdout`, `stderr`, `exit_code`, `duration_ms`, `test_counts`, `failing_tests`, `reference_fix_status`, `limitations`.

**`reports/sample_evidence_report.json`** (1554 bytes) — a single hand-written BL-001 report. It claims a real upstream link (`pallets/flask` issue #4856 / PR #4935, `fix_commit_sha: "merge_commit_of_4935"` — a placeholder string, not a SHA) and a test result (`"exit_code": 1`, `"duration_ms": 184`, `"test_counts": {"passed": 10, "failed": 2}`, `"stdout": "assert None == '/shop/items' ... FAILED"`). The `stdout` value is a **one-line paraphrase**, not a captured pytest stream, and the counts (10 passed / 2 failed = 12 tests) do not correspond to the 13 test functions that exist.

**`.pytest_cache/` is stale.** `v/cache/nodeids` lists **17** node IDs including `tests/test_config.py::test_config_from_missing_file`, `tests/test_config.py::test_config_from_valid_file`, `tests/test_errors.py::test_default_handler`, `tests/test_errors.py::test_error_handler_lookup` — **none of which exist in the current test files**. `v/cache/lastfailed` lists **11** failures, including trivially-passing tests such as `tests/test_unaffected.py::test_app_creation` — a signature of a collection/import failure, not of real assertion failures.

### 9.7 Is this a real corpus or a toy? — **A toy, with a real historical shadow**

`sample_repo/README.md:5-6` states it plainly: "This is a **controlled, synthetic benchmark fixture** … It is NOT part of BugLens AI, NOT derived from Flask's source, and NOT a production framework."

**The toy:** 235 LOC, 10 modules, 13 test functions, 1 commit, 0 issues on disk, 0 history files, 0 scripts.

**The real corpus lives elsewhere:** `buglens_bug_corpus/data/bugs_clean.jsonl` — **72 records** (72 lines; `bugs.jsonl` also 72), each a real `pallets/flask` bug with real `buggy_commit_sha`, `fix_commit_sha`, `fix_pr_url`, `changed_files`, `changed_symbols`, `regression_test_files`, `test_command` (e.g. `FLASK-3456` → `buggy_commit_sha: c12d9f8b490c56fcba7ad793249ab14441c544d6`, `fix_commit_sha: a75315028cc7b8219f2ec28c7c7c7beb92c113c2`, `changed_files: ["src/flask/helpers.py"]`). Schema: `buglens_bug_corpus/schema/bug_record.schema.json`.

### 9.8 Is there ground truth (known bug, known fixing commit, known test)?

**Partially — and the link is broken in three places.**

**What exists:**
- A defect catalogue: `sample_repo/DESIGN_PLAN.md:20-34` — 13 rows, BL-001 … BL-013, each with module, difficulty, category, historical source (FLASK-4935, FLASK-4063, FLASK-4036, FLASK-3456, FLASK-3124, FLASK-3964, FLASK-4132, FLASK-4560, FLASK-4230, FLASK-3179, FLASK-2936, FLASK-0415, FLASK-2665), expected vs actual behaviour, and the **test file** that is supposed to catch it.
- A reference fix for BL-001: `code_intelligence/oracle_reference/blueprints_fixed.py:17-26` (`register_blueprint` propagating the combined prefix).
- A verification script: `code_intelligence/oracle_reference/verify_fix.py:7-16` (`check_buggy()`), but `check_fixed()` at `:18-20` is a **`pass` stub** — the script only ever prints, it never verifies the fixed path.

**What is missing / broken:**
1. **No fixing commit exists in `sample_repo`'s git history.** There is exactly one commit, the buggy baseline. `sample_repo/DESIGN_PLAN.md:48` claims "Buggy: `sample_repo/` `.git` at `buggy-baseline` (current: 7dd41da — will rebuild with 12 defects)" — the actual SHA is `82d6febe4081e70436bd38dc43208a2a35d647bc`, and there is no "will rebuild" second commit.
2. **The BL-001 fix is present but uncommitted in the working tree** (§2.1) — so the on-disk tree is the *fixed* tree, while the pinned SHA is the *buggy* tree. The two disagree, and nothing detects it.
3. **The `inputs/` directories that should hold the historical ground truth are empty** (§9.4), so the sample repo is not actually wired to the corpus.
4. **The defect catalogue counts are internally inconsistent.** `sample_repo/DESIGN_PLAN.md:18` says "12 seeded"; the table lists **13** rows (BL-001…BL-013); the difficulty breakdown at `:36-39` sums to 12 (Easy 3 + Medium 6 + Hard 3) leaving one defect unclassified; and the git commit message says "12 seeded defects (BL-001 to BL-013)".
5. **Several regression tests are vacuous or self-admitted placeholders** — see §10.

**Bottom line:** the *real* ground truth (real buggy SHA → real fix SHA → real test) exists for the 72 flask corpus records, but the *sample repo* has no executable ground truth: no fix commit, and a working tree that already contains the fix.

---

## 10. KNOWN GAPS

### 10.1 Literal TODO / FIXME / stub markers

`rg -i "TODO|FIXME|XXX|HACK|NotImplemented"` over `code_intelligence/**/*.py` → **zero matches**. There are no TODO/FIXME comments. (The only `fake`/`stub` hits are the `fake_run` test doubles in `code_intelligence/tests/test_graphify_adapter.py:88, 102, 130, 134, 144, 148, 159, 163`.)

The real gaps are therefore **silent** — undocumented in-code and, in several cases, in the docs too.

### 10.2 Hardcoded values, stubs and contradictions (file:line)

**Test runner**
| Location | Issue |
|---|---|
| `code_intelligence/test_runner/runner.py:49` | Hardcoded gate `(root / "tests" / "test_blueprints.py").is_file()` — the runner refuses any repo lacking that exact file. |
| `code_intelligence/test_runner/runner.py:59` | Hardcoded `env["PYTEST_ADDOPTS"] = "-v -p no:cacheprovider"` — overrides the caller's pytest options. |
| `code_intelligence/test_runner/runner.py:61` | Timeout hard-capped at `60` regardless of `TEST_TIMEOUT_SECONDS`. |
| `code_intelligence/test_runner/runner.py:62-63` | Hardcoded `[-20000:]` stdout/stderr truncation (silently discards earlier output). |
| `code_intelligence/test_runner/runner.py:65` | `PASSED if returncode == 0 else FAILED` — no exit-code-2/5 classification (plan required it: plan `:155`). |
| `code_intelligence/test_runner/runner.py:69` | Only `TimeoutExpired` is caught; other OSErrors escape `run_tests`. |
| `code_intelligence/test_runner/runner.py:54` | `os.environ.copy()` — full secret inheritance into executed repo code. |

**Localisation / graph**
| Location | Issue |
|---|---|
| `code_intelligence/symbols/localize.py:33-102` | 68-word hardcoded English `STOPWORDS` frozenset (no localisation; non-English bug reports degrade). |
| `code_intelligence/symbols/localize.py:25-31` | Hardcoded `MIN_TERM_LEN=3`, `MAX_CANDIDATES=5`, `OVERLAP_THRESHOLD=1.0`, `HISTORY_BOOST=0.5`, weights `2.0/1.0/0.5`. |
| `code_intelligence/symbols/localize.py:183` **and** `:186` | `ranked` list initialised **twice** (duplicate statement) — dead code; already logged as a deferred minor at `code_intelligence/IMPL_LOG.md:30`. |
| `code_intelligence/graph/builder.py:11-12` | `MAX_FILE_BYTES = 500 * 1024`, `MAX_SYMBOLS_PER_FILE = 1000` — the symbol cap is **silent** (no warning), logged at `code_intelligence/IMPL_LOG.md:30`. |
| `code_intelligence/graph/builder.py:23-36` | `_file_symbols` collects only **top-level** classes/functions and **direct** methods — nested functions and nested classes are dropped; logged at `code_intelligence/IMPL_LOG.md:30`. |
| `code_intelligence/graph/builder.py:135`/`:148` | `GraphEdge.kind="calls"` is declared (`code_intelligence/graph/models.py:20`) but **never emitted** — dead enum member. |
| `code_intelligence/graph/builder.py:142-148` | Import edges are **not deduplicated**; logged at `code_intelligence/IMPL_LOG.md:30`. |
| `code_intelligence/graph/graphify_adapter.py:38-39` | `EXTRACT_TIMEOUT_SECONDS = 300`, `CLUSTER_TIMEOUT_SECONDS = 180`. |
| `code_intelligence/graph/graphify_adapter.py:204-210` | `load_graphify_json` returns a raw dict that **no production code consumes**. |

**Oracle reference**
| Location | Issue |
|---|---|
| `code_intelligence/oracle_reference/verify_fix.py:18-20` | `check_fixed()` is a **`pass` stub** — the "verification script" never verifies a fixed build. |
| `code_intelligence/oracle_reference/verify_fix.py:25` | `print("Expected failure in tests/test_blueprints.py: True")` — prints a hardcoded `True` that is not derived from anything. |
| `code_intelligence/oracle_reference/verify_fix.py:26` | Hardcoded absolute path `D:\\BugLens\\code_intelligence\\oracle_reference`. |

**Backend / DB**
| Location | Issue |
|---|---|
| `backend/app/services/investigation_service.py:370` | Hardcoded test command `"pytest tests/test_blueprints.py -q"` — **only ever runs the BL-001 regression file**, regardless of the reported defect. |
| `backend/app/repositories/investigation_repository.py:428` | `code_evidence.commit_sha` hardcoded to `""`. |
| `backend/app/services/investigation_service.py:602`, `:605` | `ErrorCode.SANDBOX_ERROR` (`shared/errors/codes.py:14`) is raised for **graph generation** timeout/unavailability — the error code is misnamed for the only place it is used. |

**Config declared but never read**
| Location | Issue |
|---|---|
| `.env.example:86`, `.env:66` | `SAMPLE_REPO_COMMIT_SHA` — read by **zero** Python code. |
| `.env.example:88`, `.env` | `TEST_COMMAND_ALLOWLIST_DEMO` — read by **zero** code (grep: only the two env files). |
| `.env:70`, `.env.example:90` | `SANDBOX_NETWORK=none` — read by **zero** code. |
| `.env:71-72`, `.env.example:91-92` | `SANDBOX_MEMORY_LIMIT`, `SANDBOX_CPU_LIMIT` — read by **zero** code. |
| `.env:69`, `.env.example:89` | `SANDBOX_IMAGE=buglens-sandbox:latest` — the image does not exist (`docker/` has no sandbox file). |

**Documentation drift**
| Location | Issue |
|---|---|
| `code_intelligence/README.md:3` | "Status: **Planned**. No analysis code exists yet." — **false**; the module is fully implemented. |
| `code_intelligence/README.md:55`, `:75` | Documents `run_tests(commit_sha, command)`; the real signature is `run_tests(repo_root, command, commit_sha="")` (`code_intelligence/test_runner/runner.py:41`). |
| `code_intelligence/README.md:83` | "Infra: Docker sandbox for controlled execution." — no sandbox exists. |
| `code_intelligence/test_runner/README.md:6` | "must be a permitted `pytest` invocation inside the repo" — the allow-list accepts any relative path (`code_intelligence/test_runner/allowlist.py:85`). |
| `code_intelligence/test_runner/README.md:8` | Suggests `discover.py` — **does not exist**. |
| `code_intelligence/evidence/README.md:7` | Suggests `test_evidence.py` inside `evidence/` — **does not exist**. |
| `code_intelligence/symbols/README.md:7` | Suggests `scoring.py` — **does not exist** (scoring is inline in `localize.py`). |
| `code_intelligence/repository/README.md:5` | Suggests `repo.py` and `filters.py` — **neither exists**. |
| `code_intelligence/tests/README.md:6` | Suggests `test_ast_indexer.py` — **does not exist**. |
| `code_intelligence/parsing/README.md:7` | Suggests `tree_sitter.py` — **does not exist**. |
| `docker/README.md:16-17` | Lists `sandbox.Dockerfile` and `sandbox-entrypoint.sh` as "*(planned)*" — accurate, but `docker-compose.yml:16-17` claims the sandbox "is a separate, isolated container". |
| `docker-compose.yml:16-17` | Factually false — no sandbox container exists; pytest runs inside the backend container as root. |
| `code_intelligence/IMPL_LOG.md:29` | "pytest code_intelligence/tests -q **11/11** PASS" — the suite now has **42** test functions across 8 files. |
| `code_intelligence/IMPL_LOG.md:30` | Lists 8 "deferred minors" that remain unfixed (duplicate `ranked` init, silent symbol cap, dropped nested symbols, undeduplicated import edges, coarse relative-import fallback, `end=None` snippet slice, `lstrip` prefix bug, `repo_path=None` indexes cwd). |
| `MEMBER4_DEV_LOG.md:9` | Claims `sample_repo/` `.git` was **removed**; it is present. |
| `sample_repo/DESIGN_PLAN.md:4` | "**71** verified records" — the corpus has **72**. |
| `sample_repo/DESIGN_PLAN.md:48` | "current: 7dd41da" — actual HEAD is `82d6febe4081e70436bd38dc43208a2a35d647bc`; and "will rebuild with 12 defects" never happened. |
| `sample_repo/README.md:13`, `:35`, `:38` | Reference `inputs/history/historical_records.jsonl`, `inputs/source_manifest.json`, `reports/baseline_commit.md`, `scripts/verify_fix.py` — **all four absent**. |
| `sample_repo/IMPL_LOG.md:4` | Lists `inputs/` contents and `reports/` as if populated; `inputs/` is empty. |

**Sample-repo self-admitted placeholders and vacuous assertions**
| Location | Issue |
|---|---|
| `sample_repo/tests/test_requests.py:11` | `pass  # Actual caching test requires more framework; this is placeholder` — BL-013's "regression test" asserts nothing. |
| `sample_repo/tests/test_routing.py:11` | `assert result == "/static/file.txt"  # Will pass (not strict enough — this is a weak regression)` — asserts the buggy behaviour. |
| `sample_repo/tests/test_errors.py:24` | `assert result is not None` — vacuous. |
| `sample_repo/tests/test_views.py:24` | `assert index is not None` — vacuous. |
| `sample_repo/src/tinyroute/context.py:8` | `push()` → `pass` (never implemented). |
| `sample_repo/src/tinyroute/routing.py:23` | `pass  # Missing logic — bug` (the seeded BL-004/BL-005 defect). |
| `sample_repo/src/tinyroute/config.py:17-19` | `except Exception: pass` — the seeded BL-012 silent-skip defect. |
| `sample_repo/src/tinyroute/app.py:10-14` | Seeded BL-002 shared-class-state defect (`_shared_registry`). |
| `sample_repo/.pytest_cache/v/cache/nodeids` | Stale — lists 4 node IDs that no longer exist in the test files. |

### 10.3 Every test in `code_intelligence/tests/` and the assertion each makes

**8 files, 42 test functions.** (Counts: allowlist 7, evidence 3, graphify_adapter 10, graph_builder 3, graph_tools 5, localization_seam 2, localize 3, runner 9.)

#### `code_intelligence/tests/test_allowlist.py` (7)
| Line | Test | Assertion |
|---|---|---|
| :7 | `test_allowlist_valid_pytest_commands` | 6 commands return `(True, "")`: `"pytest sample_repo/tests -v"`, `"pytest sample_repo/tests/test_blueprints.py -q"`, `"pytest --collect-only"`, `"pytest -x --tb=short sample_repo/tests"`, `"pytest -k test_blueprint sample_repo/tests"`, `"pytest sample_repo/tests --tb=line"` |
| :18 | `test_allowlist_rejects_invalid_commands` | `[0] is False` for: `python -c '…os.system("rm -rf /")'`, `rm -rf /`, `ls -la`, `pytest; cat /etc/passwd`, `pytest && cat …`, `pytest | cat`, `pytest || cat`, `pytest > /tmp/out`, `pytest < /tmp/in`, ``pytest `cat /etc/passwd` ``, `pytest $(cat /etc/passwd)` |
| :36 | `test_allowlist_rejects_path_traversal` | `[0] is False` for `pytest ../../../etc/passwd`, `pytest ../outside`, `pytest ../../etc`, `pytest ..\..\windows`, `pytest C:\Windows`, `pytest /tmp/malicious`, `pytest /etc/passwd`, `pytest ~` |
| :48 | `test_allowlist_rejects_dangerous_flags` | `[0] is False` for `--import=os`, `--exec=code`, `--setup-plan`, `--pythonw` |
| :56 | `test_allowlist_rejects_shell_injection` | duplicates the metachar cases of :18 |
| :67 | `test_allowlist_valid_commands_return_true_with_empty_error` | `valid is True` and `error == ""` for two commands |
| :78 | `test_allowlist_invalid_commands_return_false_with_error` | `valid is False`, `isinstance(error, str)`, `len(error) > 0` for `rm -rf /` and `pytest; cat /etc/passwd` |

#### `code_intelligence/tests/test_evidence.py` (3)
| Line | Test | Assertion |
|---|---|---|
| :13 | `test_extract_evidence_combines_locations_and_tests` | `evidence.code_locations == locs`; `evidence.test_runs == tests`; `evidence.history_matches == hist`; `"register_blueprint" in evidence.summary`; `"FAILED" in evidence.summary` |
| :57 | `test_extract_evidence_handles_empty_lists` | all three lists `== []`; `"No code locations" in summary or "No test runs" in summary` |
| :69 | `test_extract_evidence_summary_includes_key_info` | `"2 code location" in summary`; `"func1" in summary or "func2" in summary`; `"PASSED" in summary`; `"FAILED" in summary` |

#### `code_intelligence/tests/test_graphify_adapter.py` (10)
| Line | Test | Assertion |
|---|---|---|
| :49 | `test_graphify_adapter_missing_repo_returns_error` | `success is False`; `"does not exist" in error` |
| :56 | `test_graphify_adapter_file_not_dir_returns_error` | `success is False`; `"not a directory" in error` |
| :65 | `test_graphify_adapter_no_graphify_installed` | (monkeypatches `_graphify_available` → False) `success is False`; `"not installed" in error.lower()` |
| :76 | `test_adapter_drives_the_documented_cli` | `success is True`; subcommand sequence `["extract","cluster-only"]`; **`"--global" not in call` for every call**; extract contains `--code-only` and `--no-cluster`; `--out` value == resolved out dir; `extract[2] == str(repo.resolve())`; cluster `--no-label` present; `html_path` == `<out>/graphify-out/graph.html`; `report_path` name == `GRAPH_REPORT.md`; `json_path` name == `graph.json` |
| :129 | `test_adapter_reports_a_nonzero_exit_with_stderr` | `success is False`; `"exit 2" in error`; `"boom: no such language" in error` |
| :143 | `test_adapter_reports_a_timeout` | `success is False`; `"timed out" in error.lower()` |
| :156 | `test_adapter_reports_missing_artifacts_honestly` | `success is False`; `"graph.json" in error`; `html_path is None` |
| :176 | `test_adapter_produces_all_three_artifacts` | **`@requires_cli` — skipped when graphify absent**; `success is True`; html/report files exist; `payload["nodes"]` truthy; html size > 1000 |
| :192 | `test_adapter_never_writes_into_the_repository` | **`@requires_cli` — skipped**; repo file listing identical before/after |
| :205 | `test_graphify_available_reports_the_real_cli` | **`@requires_cli` — skipped**; `graphify_available() is True` |

> On this machine `graphify` is not on PATH, so **3 of the 10 adapter tests are skipped** — the real-CLI path is untested here.

#### `code_intelligence/tests/test_graph_builder.py` (3)
| Line | Test | Assertion |
|---|---|---|
| :1 | `test_build_graph_indexes_bl001_file` | a `file` node path ends with `blueprints.py`; a `function` node has `symbol == "register_blueprint"` |
| :9 | `test_build_graph_ignores_non_python_and_counts_skipped` | no node path ends with `.md`; `isinstance(g.skipped_files, int)` |
| :16 | `test_build_graph_rejects_traversal_escape` | `pytest.raises(ValueError)` for `build_repo_graph("../../outside-root")` |

#### `code_intelligence/tests/test_graph_tools.py` (5)
| Line | Test | Assertion |
|---|---|---|
| :1 | `test_three_tools_end_to_end_on_tinyroute` | a hit has `symbol == "register_blueprint"`; `ranked[0].file_path` ends with `blueprints.py` |
| :15 | `test_query_symbols_tool_caps_at_top_k` | `len(hits) == 2`; every `h.reason == "symbol match: e"` |
| :24 | `test_query_symbols_tool_invalid_regex_falls_back_to_substring` | `query_symbols_tool(g, "(") == []`; `query_symbols_tool(g, "", top_k=5) == []` |
| :32 | `test_rank_candidates_tool_empty_graph_returns_empty` | `rank_candidates_tool(..., RepoGraph()) == []` |
| :42 | `test_rank_candidates_tool_history_files_boost_ranking` | `ranked[0].file_path` ends with `app.py`; `"hint" in ranked[0].reason.lower()` |

#### `code_intelligence/tests/test_localization_seam.py` (2)
| Line | Test | Assertion |
|---|---|---|
| :4 | `test_seam_returns_blueprints_for_bl001` | with `SAMPLE_REPO_PATH=sample_repo/src/tinyroute`: `locs` truthy; `locs[0].file_path` ends with `blueprints.py`; `locs[0].symbol == "register_blueprint"` |
| :18 | `test_seam_empty_without_repo_path` | with `SAMPLE_REPO_PATH` deleted: `localize(bug, []) == []` |

#### `code_intelligence/tests/test_localize.py` (3)
| Line | Test | Assertion |
|---|---|---|
| :1 | `test_localize_bl001_returns_blueprints_top1` | `locs` truthy; `locs[0].file_path` ends with `blueprints.py`; `locs[0].symbol == "register_blueprint"` |
| :16 | `test_localize_vague_bug_returns_empty` | `localize(bug, repo_path="sample_repo/src/tinyroute") == []` |
| :27 | `test_localize_uses_history_hints_without_treating_as_proof` | some location's path ends with `blueprints.py`; `"hint" in locs[0].reason.lower() or "history" in locs[0].reason.lower()` |

#### `code_intelligence/tests/test_runner.py` (9)
| Line | Test | Assertion |
|---|---|---|
| :9 | `test_parse_pytest_summary_all_failed` | `_parse_pytest_summary("…2 failed, 1 warning in 0.42s") == (0, 2, 0)` |
| :14 | `test_parse_pytest_summary_mixed` | `"…5 passed, 1 failed, 1 skipped in 0.10s"` → `(5, 1, 1)` |
| :19 | `test_parse_pytest_summary_no_summary_line` | `_parse_pytest_summary("nothing useful") == (None, None, None)` |
| :23 | `test_runner_executes_pytest_and_returns_testrun` | `command == "pytest tests/test_blueprints.py -v"`; `commit_sha == "test-sha"`; `outcome in (PASSED, FAILED)`; `exit_code is not None`; `started_at`/`finished_at`/`duration_ms` not None; `duration_ms >= 0` |
| :40 | `test_runner_parses_counts_for_quiet_all_pass_runs` | `outcome == TestOutcome.PASSED`; `passed == 2`; `failed == 0` |
| :52 | `test_runner_rejects_invalid_command` | `run_tests("sample_repo", "rm -rf /", "test-sha")` → `outcome is INCONCLUSIVE`; `error` not None; `len(error) > 0` |
| :61 | `test_runner_rejects_shell_metacharacters` | `"pytest tests/; rm -rf ~"` → `outcome is INCONCLUSIVE`; `"allowlist" in error` |
| :69 | `test_runner_handles_fast_command` | `duration_ms` not None and `>= 0`; `outcome in (PASSED, FAILED, INCONCLUSIVE)`; `started_at`/`finished_at` not None |
| :82 | `test_runner_without_env_uses_defaults` | after deleting `SAMPLE_REPO_PATH`: result not None; `command == "pytest tests/test_blueprints.py -v"`; `commit_sha == "test-sha"` |

> **Critical observation about `test_runner.py:40`** (`test_runner_parses_counts_for_quiet_all_pass_runs`): it asserts `result.passed == 2` and `result.outcome == PASSED` for `pytest tests/test_blueprints.py -q` against the **current working tree**. Given the uncommitted BL-001 fix (§2.1), both BL-001 tests pass on disk — which is precisely why this test asserts `PASSED`. **The test suite therefore validates the fixed tree, not the buggy baseline the product narrative depends on.** (Not executed during this audit; derived by reading `sample_repo/src/tinyroute/app.py:22-25` and `sample_repo/src/tinyroute/blueprints.py:27-28`.)

### 10.4 Not covered by any test in `code_intelligence/tests/`

| Behaviour | Where it lives | Test? |
|---|---|---|
| `code_intelligence/localization.py` exception → `[]` branch | `code_intelligence/localization.py:30-32` | **No** (only the env-unset branch is tested) |
| `code_intelligence/evidence/extract.py` in the pipeline | — | **Not called anywhere** (§8.3) |
| `code_intelligence/graph/builder.py` >500 KB skip | `code_intelligence/graph/builder.py:109-111` | **No** |
| `code_intelligence/graph/builder.py` malformed-file skip | `code_intelligence/graph/builder.py:116-120` | **No** |
| `code_intelligence/graph/graphify_adapter.py` `OSError` branch | `code_intelligence/graph/graphify_adapter.py:82-83` | **No** |
| `code_intelligence/test_runner/runner.py` timeout branch | `code_intelligence/test_runner/runner.py:69-72` | **No** (plan `:131-141` specified a timeout test) |
| `code_intelligence/test_runner/runner.py` `ValueError("Configured sample repository is unavailable")` | `code_intelligence/test_runner/runner.py:49-50` | **No** |
| `code_intelligence/test_runner/allowlist.py` `_ALLOWED_FLAGS` value-skip branch | `code_intelligence/test_runner/allowlist.py:131-134` | Only indirectly |
| Any coverage / SHA / graph_version behaviour | — | **Does not exist** |

---

## Appendix — Evidence index of primary sources read

- `code_intelligence/parsing/ast_indexer.py` (28 L) · `code_intelligence/parsing/README.md`
- `code_intelligence/localization.py` (32 L) · `code_intelligence/symbols/localize.py` (220 L) · `code_intelligence/symbols/model.py` (14 L) · `code_intelligence/symbols/README.md`
- `code_intelligence/graph/builder.py` (149 L) · `code_intelligence/graph/graphify_adapter.py` (215 L) · `code_intelligence/graph/tools.py` (105 L) · `code_intelligence/graph/models.py` (33 L) · `code_intelligence/graph/__init__.py`
- `code_intelligence/test_runner/runner.py` (72 L) · `code_intelligence/test_runner/allowlist.py` (143 L) · `code_intelligence/test_runner/README.md`
- `code_intelligence/evidence/extract.py` (110 L) · `code_intelligence/evidence/README.md`
- `code_intelligence/oracle_reference/blueprints_fixed.py` · `code_intelligence/oracle_reference/verify_fix.py` · `code_intelligence/oracle_reference/IMPL_LOG.md`
- `code_intelligence/README.md` · `code_intelligence/IMPL_LOG.md` · `code_intelligence/tests/*` (8 files) · `code_intelligence/repository/README.md`
- `sample_repo/**` (full inventory) · `sample_repo/.git` (1 commit) · `sample_repo/DESIGN_PLAN.md` · `sample_repo/README.md` · `sample_repo/IMPL_LOG.md` · `sample_repo/pyproject.toml` · `sample_repo/reports/*`
- `tests/fixtures/graph_fixture_repo/**` (5 files: `src/pkg/core.py` 11 L, `src/pkg/util.py` 8 L, `src/pkg/__init__.py` 0 L, `tests/check_core.py` 5 L)
- `docs/decisions/0006-demo-runtime.md` (40 L) · `docs/MASTER.md` (§11, §12, §13, §17, §18, §20.3.3–20.3.7) · `docs/TECHNICAL_ARCHITECTURE.md` (§4, §6.3, §7)
- `docs/superpowers/plans/2026-10-14-member4-graphify-localization-master.md` (395 L) · `docs/superpowers/plans/2026-10-15-member4-code-intelligence-implementation.md` (430 L)
- `MEMBER4_DEV_LOG.md` (13 L)
- `shared/api_contracts/models.py` (`CodeLocation` :172, `TestRun` :207, `CodeEvidence` :223, `InvestigationCreateRequest` :60) · `shared/enums/status.py` (`TestOutcome` :36)
- `backend/app/services/investigation_service.py` (:340–459, :499–521, :541–584) · `backend/app/services/evidence_service.py` (:96–109) · `backend/app/repositories/investigation_repository.py` (:91–107, :423–447, :511–517)
- `ai/workflows/localization_agent.py` (154 L) · `ai/prompts/planner_prompt.py` (69 L) · `ai/llm/fallback.py`
- `database/schema.sql` (all 12 tables) · `database/migrations/*` · `pyproject.toml` · `.env` / `.env.example` (keys only) · `docker/backend.Dockerfile` · `docker-compose.yml` · `docker/README.md`
- `buglens_bug_corpus/data/bugs_clean.jsonl` (72 records) · `buglens_bug_corpus/schema/bug_record.schema.json`
