# Design: Report Polish, Real Graphify, Canvas Rework (2026-10-17)

**Status:** DRAFT — awaiting user approval. Implementation plan: `docs/superpowers/plans/2026-10-17-report-canvas-graphify-hardening.md`.

## Why (user intent)

The report page must stop looking "bugged": every static/placeholder label replaced with real backend
data, the topology must show the **actual sample-repo code graph** (which process links to what), the
investigation flow must read like the supplied design (vertical stages + node inspector + telemetry +
log tail), and the historical-evidence section must be full-width at the bottom with a real terminal
output on the test-run card. Nothing may be fabricated; when it is unavailable, say so honestly.

## Audit findings (current state)

| # | Finding | Truth |
|---|---------|-------|
| A1 | Report header `REPORT STABILIZED · SYnthesized` (ReportPage:309-310) | Hardcoded decoration, no backend meaning |
| A2 | `AST CLUSTER` chip (474) | Hardcoded; no cluster analysis exists |
| A3 | `AST Tree View (unavailable)` dead button (490) | Graph data exists but is never rendered |
| A4 | `EMBEDDING VECTORS` header chip (557) | **False** — demo runs TF-IDF fallback, not embeddings |
| A5 | `[SYNTHETIC: EMBEDDING MATCH]` per match (568) | Half-true: `synthetic` flag is real, "EMBEDDING MATCH" is not |
| A6 | `graphify.html` artifact (backend `_generate_graph`, investigation_service:247-267) | **Stub**: static 2-column SVG, one dark box per code location; ignores real graph modules |
| A7 | Real graph pipeline EXISTS: `code_intelligence/graph/builder.py` (stdlib AST; files/classes/functions, `defines`/`imports` edges; tested) + `parsing/ast_indexer.py` + optional Graphify-Labs CLI adapter | Verified live in container: **78 nodes / 78 edges** from sample_repo |
| A8 | Historical Evidence + Test Runs layout | Test Runs cramped; log output hidden behind tiny "Show logs" toggle; history section is grid-bound, not full-width |
| A9 | Flow canvas (`/investigations/{id}`) | Fixed 1720px artboard, awkward fit, clicking cards yields little actionable info; no per-stage inspector |
| A10 | "SYNTHESIZED" question (user) | Answered above — it is hardcoded text, not a pipeline status |
| A11 | OpenRouter (user question) | **Real**, not synthetic: `ai/llm/providers.py` POSTs `https://openrouter.ai/api/v1/chat/completions` with `OPENROUTER_API_KEY`, model from env (default `openai/gpt-4o-mini`); JSON plan parsed+validated; heuristic fallback on failure. Frontend receives LLM output via `POST /api/v1/investigations` (plan generated in background) → `GET /{id}` steps → `GET /{id}/report` hypotheses/facts |
| A12 | History/RAG (user question) | Demo corpus = 6 synthetic seeds; SQLite FTS5 + TF-IDF + RRF fusion; `RetrievalDiagnostics.embedding_backend = "tfidf-fallback"` is already stored **per investigation** in the report contract. A real history DB from a teammate slots in: re-ingest, re-index, `synthetic=false`, embeddings become real — the honest labels below make that handover zero-rework |
| A13 | `View Diff (unavailable)` | Honest-disabled; unchanged |

## Decisions (revised per user's plan audit, 2026-10-17)

**D1 — Graphify rebuild (user's "graphical view of sample repo").**
Backend `_generate_graph` calls `code_intelligence.graph.builder.build_repo_graph(SAMPLE_REPO_PATH)`
(backend → public seam, module-compliant), then renders a **self-contained interactive HTML artifact**
at the same `graphify.html` path, so the existing `GET /investigations/{id}/graphify` FileResponse and
frontend `GraphView` iframe keep working.
- The artifact renders the **"Code Graph"** tab (NOT "Call Graph" — the builder provides file/symbol
  structure and `defines`/`imports` edges, not function-call edges): pan/zoom vanilla-JS canvas, file
  groups + symbol nodes, `defines` + `imports` edges, flagged investigation locations outlined.
- Second tab **"AST Tree"**: file→class→function indented tree from the same graph (never claim
  a call graph).
- **Metadata delivery (explicit contract):** new endpoint `GET /api/v1/investigations/{id}/graphify/meta`
  returning `GraphifyMetaResponse{available: bool, schema_version, files, symbols, edges, invalid_files,
  truncated, dropped_symbols, dropped_files}` — documented in `API_CONTRACTS.md`. **Unknown
  investigation id → the standard 404 error envelope; an existing investigation without an artifact →
  `200 {available: false}`.** The topology chip renders `{files} FILES · {symbols} SYMBOLS · {edges}
  EDGES` (or the truncation note) from this endpoint, or `GRAPH UNAVAILABLE` when `available: false`;
  the process view re-fetches meta when the investigation status turns terminal so it can never stay
  stale after generation completes.
- **graph.json (versioned schema):** `{schema: "buglens.repo-graph.v1", nodes[], edges[],
  stats: {files, symbols, edges, invalid_files}, truncated, dropped_symbols, dropped_files}` written
  beside the artifact for the future agent-consumption phase; the meta endpoint reads `stats` from this
  file (never recounts). Not consumed by the UI in this phase.
- **Robustness rules:** context-specific escaping — human-readable HTML content is `html.escape`d; the
  graph JSON data block is embedded as `<script type="application/json">` with **JSON-safe
  serialization** (`<`, `>`, `&`, U+2028/29 escaped to `\uXXXX` so `</script>` cannot terminate the
  block; parsed with `JSON.parse`, no eval); node cap 2000 applied to **symbol nodes first, then file
  nodes** if files alone exceed the cap — with **deterministic ordering applied before any retention
  decision** (nodes by `(kind, file_path, start_line, name)`, edges by `(kind, source, target)`) so
  repeated builds retain identical nodes, verified by a regression test; **every edge referencing a
  dropped node is removed after truncation** (no dangling edges; `stats.edges` counts only retained
  edges). graph.json carries `stats {files, symbols, edges, invalid_files}` (post-cleanup counts) plus
  `truncated`, `dropped_symbols`, `dropped_files` (banner shows what was dropped); files that fail to
  read/parse are excluded from the graph and counted only in `stats.invalid_files`; invalid repo path /
  empty repo / fully unparseable repo → ValueError → stage SKIPPED + limitation; flagged location
  matching = `file_path` equality + symbol/line containment, unmatched flagged locations shown in the
  legend as "not in graph"; artifacts are per-investigation-id directories so they are never stale
  across investigations.
- Fallback discipline: builder failure → stage SKIPPED + limitation string (stage status reflects
  artifact generation, which is that stage's actual work — the semantics are documented); no
  fabricated graph ever.

**D2 — Honest labels (revised).**
- Header: `report.generated_at` (exact backend field) formatted, plus a **deterministic test-outcome
  aggregation chip** with the rule: zero runs → `NO TEST RUNS`; any `FAILED` → `FAILED`; else any
  `INCONCLUSIVE` → `INCONCLUSIVE`; else any `NOT_RUN` → `NOT RUN`; else `PASSED`. Verification pill
  already exists.
- Topology chip: from `GET .../graphify/meta` (above), `GRAPH UNAVAILABLE` default.
- History header chip: literal `HYBRID · {report.retrieval.embedding_backend}` — the backend writes
  this value **only after search actually ran** (diagnostics are produced by the executed pipeline),
  so the label never precedes a real backend. `embedding_backend` missing/null → chip omitted.
- Per-match provenance: render a label **only when `match.synthetic` is present**: `true` →
  `SYNTHETIC SEED`; `false` → `LIVE RECORD`; missing/unknown → **no label** (never default to
  LIVE RECORD).
- Static UI copy (headings like "Node Inspector", helper sentences) is allowed hardcoding — the rule
  is **zero fabricated statuses, measurements, evidence, or operational claims**.

**D3 — Report layout (revised).**
- Two-column block: Root-Cause Hypotheses | Verified Facts + Remaining Unknowns; **Test Runs** as a
  full-height card in the second column; **Historical Evidence Correlated full-width attached at the
  bottom** with larger cards.
- Test-run **terminal panel**: header `$ {run.command}` (real) + `exit:{run.exit_code}`; body shows
  `run.stdout` and `run.stderr` distinctly labelled, rendered as text (never executed), scrollable,
  capped at ~400 lines with a "…N lines truncated" tail note. **Expanded by default iff outcome is
  FAILED or INCONCLUSIVE**; collapsed otherwise. If both outputs are empty → honest body
  "No output captured for this run." `TestRun` contract already exposes `command`, `exit_code`,
  `stdout`, `stderr` (verified in `shared/api_contracts/models.py`) — no backend change needed for
  this piece.

**D4 — Flow diagram rework (design image; revised).**
`/investigations/{id}` becomes the "investigation process" view (old horizontal FlowCanvas + minimap
removed entirely from this page):
- **Stage mapping (explicit, in `stageMapping.ts`):** the 7 UI stages submit/retrieve/localize/graph/
  plan/tests/report map onto the backend plan steps by step name; submit derives from record
  `created_at`, report from terminal status + `updated_at`/`generated_at`. A UI stage whose mapped
  backend step has no timestamps renders with status from step status and **no event lines** — a
  missing timestamp never becomes a success event. Unknown/extra backend steps are listed verbatim
  in the inspector rather than silently swallowed.
- **Center column:** vertical stage cards 01–07 (number, title, real one-line detail, status pill,
  chevron). The ACTIVE card shows an **indeterminate progress indicator** — percentages are never
  invented.
- **Right column — Node Inspector (real per-stage data):** Submit → bug summary; Retrieve →
  `history_matches` count + top match title + score; Localize → `code_locations` count + paths;
  Graph → graphify meta counts or the `graphify:` limitation line; Plan → hypotheses with statuses;
  Tests → run outcome/counts + command; Report → facts/unknowns counts. Explicit empty states for
  every section ("none yet", "unavailable", "not generated").
- **Execution telemetry:** STARTED = `created_at`; while RUNNING, ELAPSED = now − `created_at`
  (ticking client value, labelled "elapsed"); when terminal, DURATION = `updated_at − created_at`
  (persisted execution duration, labelled); missing timestamps → value shown as "—", never invented.
  EVIDENCE = `|hypotheses| + |code_locations| + |test_runs| + |history_matches|` (distinct records,
  no double-count), each summand shown individually in the inspector.
- **Activity log = "STEP TIMELINE":** deterministic event list derived from `steps[]`: for each step,
  `started` and `finished`/`error` events sorted by timestamp with (timestamp, step order) as the
  sort key; equal timestamps → step order; errors supersede finished for the same step; events with
  no timestamp are omitted. No fabricated log content.
- No worker pods, hostnames, usernames, or fake timestamps from the mock.

**D5 — Non-goals.** Real embeddings/colab DB integration (waiting on teammate handover — D2 makes it
plug-compatible); streaming server logs; LLM consumption of graph.json ( subsequent phase); actual
function-call edges.

## Success checks (acceptance matrix)

**Backend/contract**
- graph.json + HTML from a fixture repo contain the fixture's known files, symbols, defines/imports
  edges; dynamic strings escaped in HTML; JSON in the artifact parses.
- graph.json carries `stats {files, symbols, edges, invalid_files}` with counts computed **after edge
  cleanup**; `GraphifyMetaResponse` is generated from that same `stats` object plus `truncated`,
  `dropped_symbols`, `dropped_files` — meta and artifact can never disagree.
- Truncation is deterministic: nodes/edges sorted before retention, dropped nodes' edges removed, and a
  regression test proves repeated builds (incl. truncation at a forced small cap) retain byte-identical
  node and edge lists; no dangling edges after truncation.
- Graph-build failure → stage SKIPPED + limitation, investigation still COMPLETES (stage status not
  falsely DONE); `graphify/meta` consistent with the artifact (`available` ↔ artifact exists); unknown
  id → 404 error envelope, existing id without artifact → `{available: false}`.
- Report endpoint, `{id}` endpoint, and meta endpoint documented in `API_CONTRACTS.md` with the exact
  `GraphifyMetaResponse` shape; legacy investigations (no artifact, no timestamps) remain readable
  (honest "—"/GONE states).
- Test-run contract fields verified for command/exit_code/stdout/stderr incl. empty-output runs.

**Frontend**
- Zero/mixed/failed test runs produce the correct aggregation label; provenance label appears only
  when `synthetic` is present; embedding chip follows `report.retrieval` only.
- Missing graph meta → `GRAPH UNavailable` (no stale counts); indeterminate progress only; timeline
  deterministic with missing-timestamp handling; terminal shows real text and never executes it.
- Legacy report page and canvas page render for old investigations.

**E2E**
- Playwright: both graph tabs + flagged-location highlight; completed / failed / running / empty
  investigations at 1366px; zero console errors; full suites green; Docker rebuild verified.

