# BugLens Test Tickets — sample_repo/src

Use these as bug reports in the UI (`+ Triage Bug`) to exercise the full
investigation pipeline against `sample_repo/src/tinyroute`. Each ticket is
grounded in a real seeded defect; the "Expected" block is what a correct
run should produce so you can verify the system is working end-to-end.

Run with: `SAMPLE_REPO_PATH=.../sample_repo`, `LLM_PROVIDER=heuristic` (or openrouter),
PostgreSQL up (docker compose). Test command executed by the runner:
`pytest tests/test_blueprints.py -q` (BL-001 regression; passes after the fix).

---

## Ticket 1 — Shared registry state leaks between App instances (BL-002)

**Title:** `App instances share a route registry; creating two apps duplicates routes`

**Description:** When two `App()` instances are created in the same process, routes
registered on one instance also appear on the other. `App.__init__` binds
`self._route_registry = App._shared_registry`, a class-level dict, so state leaks
across instances. Config loading also silently ignores read errors.

**Repro steps:**
1. `a = App(); a.register_blueprint(parent_bp)` (parent has `/items`).
2. `b = App()` (fresh instance, no blueprints registered).
3. Observe `b.routes` is non-empty / `b.url_for("items")` returns a path.

**Stack trace:**
```
File "src/tinyroute/app.py", line 14, in __init__
    self._route_registry = App._shared_registry
AttributeError/leak: class-level shared state causes duplication across instances
```

**Expected investigation output:**
- Code locations: `sample_repo/src/tinyroute/app.py` (class `App`, `__init__`, `_shared_registry`), `sample_repo/src/tinyroute/config.py` (`Config.from_file`).
- Hypothesis mentions shared/class-level state or registry duplication.
- Test outcome: the runner's `pytest tests/test_blueprints.py -q` still **PASSED** (2 passed) — the seeded BL-001 fix is intact; BL-002 is a separate defect not covered by that test, so the report correctly shows `PASSED` test outcome but `NEEDS_REVIEW` verification (a passing test alone is not proof).
- History: 0 matches (or synthetic seeds) — honest "no similar historical reports".
- Graph: real AST graph with `app.py`, `blueprints.py`, `config.py` nodes + imports edges.

---

## Ticket 2 — Error handler rejects Exception subclasses (BL-008, BL-009)

**Title:** `HandlerRegistry.register raises ValueError when given an Exception subclass`

**Description:** `HandlerRegistry.register(code_or_exc, handler)` does
`isinstance(code_or_exc, Exception)` which is True for Exception *subclasses* passed
as classes? Actually `isinstance(Exception, Exception)` is False, but the check is
meant to reject instances. The defect: registering `Exception` (a class) is
rejected because... (see BL-008). Nested handler lookup returns the wrong
(most-general) handler first instead of the most specific.

**Repro steps:**
```
from src.tinyroute.handlers import HandlerRegistry
reg = HandlerRegistry()
reg.register(Exception, lambda: "general")
reg.register(404, lambda: "not_found")
reg.handle(SomeException())  # returns wrong handler
```

**Stack trace:**
```
File "src/tinyroute/handlers.py", line 18, in register
    if isinstance(code_or_exc, Exception):
        raise ValueError("Handler must be class or code, not instance")
```

**Expected investigation output:**
- Code locations: `sample_repo/src/tinyroute/handlers.py` (`HandlerRegistry.register`, `handle`).
- Hypothesis mentions handler ordering / isinstance check.
- Test outcome: `PASSED` (BL-001 regression test unaffected).
- Report: facts include the user-reported issue; unknowns include "root cause unverified".

---

## Ticket 3 — Static path trailing slash / empty static_folder (BL-004, BL-005)

**Title:** `normalize_url_path does not strip trailing slash; match_route fails on empty static_folder`

**Description:** `normalize_url_path("/static/file.txt")` returns the path unchanged
instead of normalizing trailing slashes. `match_route` returns `None` for arbitrary
paths when `static_folder` is empty because no rule is created.

**Repro steps:**
```
from src.tinyroute.routing import normalize_url_path, match_route
from src.tinyroute import App
assert normalize_url_path("/static/file.txt/") == "/static/file.txt"  # fails
app = App()
assert match_route(app, "/anything") is not None  # fails
```

**Stack trace:**
```
File "src/tinyroute/routing.py", line 24, in normalize_url_path
    return path  # BUG: No normalization
```

**Expected investigation output:**
- Code locations: `sample_repo/src/tinyroute/routing.py` (`match_route`, `normalize_url_path`).
- Test outcome: `PASSED`.

---

## Ticket 4 — Stale session state in RequestContext.copy() (BL-011)

**Title:** `RequestContext.copy() returns empty session instead of current session state`

**Description:** `RequestContext({"user": "alice"}).copy()` returns a context whose
`session_state` is empty instead of `{"user": "alice"}`. The `copy_current_request_context`
decorator also resets session state to `{}`.

**Repro steps:**
```
from src.tinyroute.context import RequestContext
ctx = RequestContext({"user": "alice"})
assert ctx.copy().session_state.get("user") == "alice"  # fails
```

**Stack trace:**
```
File "src/tinyroute/context.py", line 12, in copy
    new_ctx = RequestContext(self.session_state)  # BUG: Should copy current session
```

**Expected investigation output:**
- Code locations: `sample_repo/src/tinyroute/context.py` (`RequestContext.copy`, `copy_current_request_context`).
- Test outcome: `PASSED`.

---

## Ticket 5 — Silent config load failure on bad encoding (BL-012)

**Title:** `Config.from_file silently ignores read errors on wrong encoding`

**Description:** `Config.from_file` catches all exceptions and `pass`es, so a file
with wrong encoding produces an empty config with no error reported.

**Repro steps:**
```
cfg = Config()
cfg.from_file("nonexistent_or_wrong_encoding.conf")  # no error, empty values
```

**Stack trace:**
```
File "src/tinyroute/config.py", line 16, in from_file
    except Exception:
        pass  # BUG: Should report error but silently continues
```

**Expected investigation output:**
- Code locations: `sample_repo/src/tinyroute/config.py` (`Config.from_file`).
- Test outcome: `PASSED` (config test only checks the happy path).

---

## How to verify the system

1. Start the stack: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`.
2. Open `http://localhost:8080`, click `+ Triage Bug`.
3. Paste Title + Description from a ticket above; set Source = `MANUAL`.
4. Submit. The investigation page should show stages progressing (real, 2–5s with heuristic, 20–70s with openrouter).
5. Open the report. Verify:
   - **Code locations** point at the files listed in "Expected" (real AST localization).
   - **Hypotheses** mention the defect (real LLM/heuristic, not fabricated).
   - **Test outcome** = `PASSED` (the runner executes the real BL-001 regression test).
   - **History** = 0 matches or synthetic seeds (honest).
   - **Graph** shows the real sample-repo AST (files + symbols + imports edges).
   - **LLM Telemetry** section shows the real call (provider/model/latency/tokens) when openrouter is used; empty when heuristic.
   - **Limitations** are real caveats, not fabricated.
6. No `SYNTHESIZED`, `AST CLUSTER`, `EMBEDDING VECTORS`, or `SYNTHETIC: EMBEDDING MATCH` chips should appear anywhere.

### Expected report invariants (all tickets)
- `verification_status` = `NEEDS_REVIEW` (passing test alone is not proof).
- `review_decision` = `PENDING`.
- `generated_at` is a real timestamp.
- Topology chip shows real counts (e.g. `10 FILES · 23 SYMBOLS · … EDGES`) or `GRAPH UNAVAILABLE`, never `AST CLUSTER`.
