# database/seeds

Seed data for local development and the demo. **Not auto-run** by Docker Compose — load explicitly
after the schema exists.

```bash
psql "$DATABASE_URL" -f database/seeds/001_example_synthetic_rca.sql
# or via a loader script:
python scripts/load_seeds.py
```

## Rules

- All historical documents are **synthetic** (`synthetic = true`) and clearly labelled.
- `affected_files` must reference **real** files that exist in `sample_repo/` at the pinned commit.
- Never seed fabricated test output or fake investigation results.
- Keep the seed set small and deterministic; `ground_truth.json` (in `data/`) maps test bugs to the
  correct seeding document for evaluation.
