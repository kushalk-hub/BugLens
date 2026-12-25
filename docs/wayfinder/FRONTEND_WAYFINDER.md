# Wayfinder — Frontend (Member 1)

**Owner:** Member 1 — Frontend Developer (Lead)
**Folder:** `frontend/`
**Branch:** `feature/frontend`
**Deadline:** All P0 frontend work merged **before 23 Oct 2026** (hackathon 24 Oct 2026).
**Source of truth:** `docs/MASTER.md` (features 6, 7, 8, 9, 10) + `docs/api/API_CONTRACTS.md` + `shared/api_contracts/`.

---

## 1. Mission

Deliver the React UI that makes BugLens's investigation, duplicate detection, code intelligence, test verification and observability **visible and trustworthy**: live agent timeline, persistent report with citations, Graphify view, test-run viewer, Prometheus dashboards, release-risk view. Thin client only — no business logic, no DB access, no external APIs.

## 2. Features you own (from MASTER.md)

| # | MASTER feature | Your deliverable |
|---|---|---|
| 6 | Interactive Agent Execution Monitoring | Live investigation timeline: workflow nodes, tool calls, retrieval, Graphify queries, status, elapsed time, test results. Polling via `GET /investigations/{id}`. |
| 7 | Persistent Investigation Reports | Report page rendering all sections: original bug, duplicate results, related issues, RCA/Confluence evidence, Graphify findings, runtime telemetry, hypotheses, proposed changes, sandbox test results, PR links. Limitations always visible. |
| 8 | Prometheus-Powered Observability | Monitoring dashboards: RPS, API latency, error rates, CPU/memory, retrieval performance, agent duration, sandbox test execution. |
| 9 | Proactive Release Risk Intelligence | Risk score + recommendations view for QA/dev release go/no-go. |
| 10 | Business Impact | Surfaces metrics that demonstrate impact (duplicate reduction, investigation time). |

## 3. Key files

- `frontend/src/` (types, services, hooks, components, pages)
- `frontend/src/types/` must mirror `shared/api_contracts/models.py` exactly.
- `frontend/package.json`, `vite.config.ts`, `.env.example` (`VITE_API_BASE_URL`).
- Tests: `frontend/src/**/*.test.*` (Vitest).

## 4. Dependencies on other members

| You need from | What | Contract |
|---|---|---|
| Member 2 (Backend/AI) | Investigation + report endpoints, live step polling, status transitions | `shared/api_contracts/`, `docs/api/API_CONTRACTS.md` |
| Member 2 | Verification status enum values (`VERIFIED`/`NOT_VERIFIED`/`NEEDS_REVIEW`/`BLOCKED`) | `shared/enums/status.py` |
| Member 3 (Retrieval) | History matches shape (`HistoryMatch.affected_files`) for MatchDiff | M2+M3+M4 sync Day 1 AM |
| Member 4 (Code Intel) | `CodeLocation` shape (file, symbol, line range, reason), `TestRun` shape (stdout/stderr, exit code) for viewers | M1+M2+M4 sync Day 1 AM |
| Member 4 | Graphify `graph.html` iframe URL for GraphView | M4 adapter ready Day 1 PM |

**You block:** nobody directly, but M2 needs your contract freeze agreement Day 1 AM.

## 5. Commands

```bash
cd frontend && npm install
cd frontend && npm run dev            # Vite dev server
cd frontend && npm run build         # tsc -b && vite build (must be 0 errors)
cd frontend && npm test              # Vitest
```

## 6. Acceptance criteria (before 23 Oct)

- [ ] `npm run build` — zero TS errors.
- [ ] `npm test` — all pass.
- [ ] Submit bug → navigates to investigation page.
- [ ] Investigation page polls and shows live steps (PENDING→RUNNING→DONE).
- [ ] Report page renders all sections + Graphify iframe; limitations always visible.
- [ ] Loading / error / empty states on every async view.
- [ ] No hardcoded API URL (use `VITE_API_BASE_URL`).
- [ ] All types mirror `shared/api_contracts` (no invented fields).

## 7. Anti-patterns

- ❌ Business logic in frontend.
- ❌ Hardcoded API URL.
- ❌ Invented fields not in `shared/api_contracts`.
- ❌ Fabricated test output — must come from real backend.
- ❌ Claiming `VERIFIED` visually without backend deterministic verdict.

## 8. First 3 actions

1. Read `docs/api/API_CONTRACTS.md` + `shared/api_contracts/models.py` + `shared/enums/status.py`.
2. Run `npm run build` to establish baseline; fix any TS errors.
3. Sync with M2/M3/M4 on `CodeLocation`, `TestRun`, `HistoryMatch.affected_files` shapes (Day 1 AM) before coding components.
