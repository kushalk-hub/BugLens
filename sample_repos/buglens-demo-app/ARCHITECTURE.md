# Architecture

```text
src/demoapp/
  api.py           thin composition layer (checkout, admin action)
  auth.py          authorization policy          (DEMO-002)
  cache.py         user cache                    (DEMO-003)
  config.py        immutable settings
  errors.py        domain error types
  models.py        User / Order / OrderItem
  repository.py    in-memory persistence (SQL stand-in)
  services.py      pricing service               (DEMO-001)
tests/
  test_services.py regression coverage for pricing
  test_auth.py     regression coverage for authorization
  test_cache.py    regression coverage for cache invalidation
  test_api.py      integration of the three layers
```

## Request path

```text
api.checkout
  -> UserCache.get            (cache)
  -> InMemoryRepository       (persistence)
  -> calculate_order_total    (pricing)
```

`api.perform_admin_action` delegates to `auth.require_admin`, which is the
single authorization gate for administrative operations.

## Deliberate non-goals

- No real database, network calls, or credentials.
- No framework dependency: the API layer is importable Python so the sample
  stays fast and deterministic for BugLens tests.
