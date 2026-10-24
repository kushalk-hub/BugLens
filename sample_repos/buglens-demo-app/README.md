# BugLens demo application (synthetic)

A small checkout/authorization/cache service used to demonstrate BugLens end to
end. **Every defect in this repository is synthetic.** No defect here is a
real production incident, and no historical issue ID is invented.

## Run the tests

```bash
python -m pytest
```

The baseline state has three failing tests (one per defect). After the fix
commit all tests pass.

## Git history

| Tag | Meaning |
|---|---|
| `buggy-baseline` | Reproducible defective state (`50f1372`) |
| `fixed` | Fixed state used for verification (`506459c`) |

The baseline commit SHA is recorded by `git rev-parse buggy-baseline` and can
be used as the pinned revision when submitting a BugLens investigation.

## Defects

See [DEFECT_CATALOG.md](DEFECT_CATALOG.md). Summary:

- **DEMO-001** — null discount crashes checkout (HIGH).
- **DEMO-002** — admin authorization is inverted (CRITICAL).
- **DEMO-003** — user cache is stale after update (MEDIUM).

## Layout

See [ARCHITECTURE.md](ARCHITECTURE.md).
