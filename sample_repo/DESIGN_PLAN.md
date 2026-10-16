# Design Plan — BugLens 10–15 Bug Benchmark (Phase 2 Expanded)

## Source of truth
- `buglens_bug_corpus/data/bugs.jsonl`: 71 verified records from `pallets/flask`
- Schema: `buglens_bug_corpus/schema/bug_record.schema.json`
- Selected patterns (verified `explicit_fix`): FLASK-4935 (nested blueprint inheritance), FLASK-4063 (URL prefix duplication), FLASK-4230 (handler ordering in nested blueprints), FLASK-4560 (error handler compatibility), FLASK-3179 (MethodView inheritance), FLASK-2936 (context copy with stale session)

## App Architecture
`tinyroute/` expanded from 4 modules to 7 modules:
- `app.py` — app lifecycle, route lookup, blueprints integration (defects 4, 5, 6)
- `blueprints.py` — nested blueprint registration (defects 1, 2, 3, 7)
- `handlers.py` — error handler resolution (defects 8, 9)
- `views.py` — class-based and decorated views (defects 10, 11)
- `context.py` — request context / session (defects 12, 13, 14)
- `config.py` — config loading (defect 15)
- `routing.py` — route matching / URL normalization (defects 4, 5)

## Defect Catalogue (12 seeded, 3 categories)

| # | ID | Module | Difficulty | Category | Historical Source | Expected | Actual (buggy) | Test |
|---|----|--------|-----------|----------|-------------------|----------|---------------|------|
| 1 | BL-001 | blueprints.py | Easy | Routing | FLASK-4935 | Child inherits prefix | Lost prefix | test_blueprints.py |
| 2 | BL-002 | app.py | Easy | Routing | FLASK-4063 | No duplication across instances | Prefix duplicates | test_blueprints.py |
| 3 | BL-003 | blueprints.py | Medium | Routing | FLASK-4036 | url_prefix works on child | Ignored | test_blueprints.py |
| 4 | BL-004 | routing.py | Easy | Routing | FLASK-3456 | Static trailing slash handled | Wrong match | test_routing.py |
| 5 | BL-005 | routing.py | Medium | Routing | FLASK-3124 | Empty static path handles | No match | test_routing.py |
| 6 | BL-006 | app.py | Hard | Behavior | FLASK-3964 | Wrapped functions comparable | TypeError | test_views.py |
| 7 | BL-007 | blueprints.py | Medium | Registration | FLASK-4132 | Multiple names work | Partial | test_blueprints.py |
| 8 | BL-008 | errors.py | Easy | Error | FLASK-4560 | All Exception subclasses accepted | Instance error | test_errors.py |
| 9 | BL-009 | handlers.py | Hard | Ordering | FLASK-4230 | Correct nested order | Wrong order | test_errors.py |
| 10 | BL-010 | views.py | Medium | View | FLASK-3179 | Methods inherited | Not inherited | test_views.py |
| 11 | BL-011 | context.py | Medium | State | FLASK-2936 | Session copied correctly | Old session | test_context.py |
| 12 | BL-012 | config.py | Easy | Config | FLASK-0415 | Silent loading works | Silent skip | test_config.py |
| 13 | BL-013 | app.py | Hard | Reg | FLASK-2665 | JSON not cached wrong | Cached wrong | test_requests.py |

## Difficulty justification
- Easy (3): Single function logic error (BL-001, BL-002, BL-012)
- Medium (6): Inter-module interaction or inheritance (BL-003, BL-004, BL-007, BL-010, BL-011, BL-013)
- Hard (3): Cross-module ordering / state / comparison (BL-005, BL-006, BL-009)

## Historical mapping rules
- Only records with `explicit_fix`, real source URL, real PR URL, changed files, and test evidence selected.
- All synthetic source paths (`tinyroute/`) explicitly different from Flask (`src/flask/`).
- Issue reports describe symptoms, not function names.
- Evidence reports link to real PR/issue URLs without implying identical source.

## Baseline / Oracle
- Buggy: `sample_repo/` `.git` at `buggy-baseline` (current: 7dd41da — will rebuild with 12 defects)
- Reference fix: `oracle_reference/` (existing, will expand)
- Not available to agent: fix files, hidden evaluation cases

## Acceptance
- 12 independent behavioral defects in one coherent application
- All have deterministic failing tests on buggy version
- All have reference fixes (verified externally)
- Evidence schema validates real report
- No secrets, no external services, offline runnable
