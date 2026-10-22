# Wayfinder — Retrieval, Database & Integrations (Member 3)

**Owner:** Member 3 — Retrieval, Database & Integrations
**Folders:** `retrieval/`, `database/`
**Branch:** `feature/retrieval-integrations`
**Deadline:** All P0 retrieval/DB work merged **before 23 Oct 2026** (hackathon 24 Oct 2026).
**Source of truth:** `docs/MASTER.md` (features 1, 2, 5, 7) + `docs/database/DATABASE_DESIGN.md` + `docs/api/API_CONTRACTS.md`.

---

## 1. Mission

Own the data layer and hybrid retrieval engine: SQLite (demo) / PostgreSQL+pgvector (product), FTS5 + TF-IDF + RRF, duplicate detection, ingestion of Jira/Confluence/RCA/comments/resolutions, webhooks, and `affected_files` enrichment for Graphify hints. Ensure retrieval plane actually runs (not disabled by default env) and reports honestly when unavailable.

## 2. Features you own (from MASTER.md)

| # | MASTER feature | Your deliverable |
|---|---|---|
| 1 | AI-Powered Duplicate Bug Detection | Semantic similarity + keyword + fuzzy search against historical Jira issues; similarity scores; previous resolutions/investigation history; recommend linking existing issue before creating new. |
| 2 | Intelligent Bug Investigation | Retrieve relevant Jira issues, Confluence docs, RCA reports, developer comments, historical resolutions via hybrid retrieval. |
| 5 | Runtime Logs and Metrics Investigation | Provide logging source integration (separate from Prometheus) for app logs. |
| 7 | Persistent Investigation Reports | Store reports; `history_matches` with `affected_files` for report rendering. |

## 3. Key files

- `retrieval/service.py` (`search_history`)
- `retrieval/hybrid_search/search.py` (FTS5 + TF-IDF + RRF)
- `retrieval/indexing/enrichment.py` (`HistoryMatch.affected_files`)
- `retrieval/webhooks/handler.py` (Jira/GitHub webhooks)
- `database/schema.sql`, `database/migrations/`
- `database/seeds/` (synthetic bugs, `synthetic=true`)
- `scripts/load_seeds.py`

## 4. Dependencies on other members

| You need from | What |
|---|---|
| Member 2 (Backend/AI) | Workflow node calls `search_history()`; node signatures agreed Day 1 AM |
| Member 4 (Code Intel) | `affected_files` format must match Graphify hints (M2+M3+M4 sync Day 1 AM) |

**You provide to others:**
- Matches with populated `affected_files` (blocks M2 report + M4 localization).
- Seeds loaded in SQLite (blocks demo).

## 5. Commands

```bash
psql "$DATABASE_URL" -f database/schema.sql          # product
python scripts/load_seeds.py                         # demo
pytest retrieval/tests -q
```

## 6. Acceptance criteria (before 23 Oct)

- [ ] Seeds loaded in SQLite.
- [ ] `retrieval/service.py` returns matches for BL-001 (blueprint prefix).
- [ ] `affected_files` populated on matches.
- [ ] Retrieval node integrated in workflow.
- [ ] Hybrid search (FTS5 + TF-IDF + RRF) works demo.
- [ ] Honest retrieval: "store unavailable" ≠ "no historical match"; match `affected_files` name files that exist in analysed repo.
- [ ] All retrieval tests pass (skipped Postgres OK).
- [ ] No secrets/tokens stored in DB; all seeded data `synthetic=true`.

## 7. Anti-patterns

- ❌ Redefine enums — import from `shared/enums/status.py`.
- ❌ Fabricate similarity scores.
- ❌ Storing secrets/tokens in DB.
- ❌ Claiming retrieval ran when disabled (must report honestly).

## 8. First 3 actions

1. Read `docs/database/DATABASE_DESIGN.md`, `docs/api/API_CONTRACTS.md`, `shared/api_contracts/models.py`.
2. Run `pytest retrieval/tests -q` baseline; load seeds via `scripts/load_seeds.py`.
3. Verify BL-001 returns a match with populated `affected_files`; sync format with M2/M4 Day 1 AM.
