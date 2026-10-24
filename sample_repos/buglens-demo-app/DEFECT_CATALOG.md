# Defect catalogue — synthetic fixtures

> **Synthetic data notice.** These defects were authored for the BugLens demo.
> They are not derived from a real incident and no historical Jira/RCA ID is
> fabricated. Where the BugLens corpus has a *genuine* match, link it manually
> through the investigation report; the sample itself claims none.

## DEMO-001 — Checkout crashes when the user has no discount

- **Severity:** HIGH
- **Type:** null handling / validation
- **Reproduction:**
  1. Create a user with `discount=None`.
  2. Create an order with one item.
  3. Call `api.checkout(...)` or `calculate_order_total(...)`.
- **Expected:** total is computed with a zero discount.
- **Actual:** `TypeError: unsupported operand type(s) for -: 'int' and 'NoneType'`.
- **Files/functions:** `src/demoapp/services.py::calculate_order_total`.
- **Resolution:** treat a missing discount as `0.0`.
- **Regression tests:** `tests/test_services.py::test_total_without_discount_treats_discount_as_zero`,
  `tests/test_api.py::test_checkout_endpoint_with_no_discount`.

## DEMO-002 — Admin authorization check is inverted

- **Severity:** CRITICAL
- **Type:** authentication / authorization
- **Reproduction:**
  1. Build a user with `role="customer"`.
  2. Call `auth.require_admin(user)` or `api.perform_admin_action(...)`.
- **Expected:** `PermissionDenied` for non-admins; admins are allowed.
- **Actual:** non-admins pass and admins are rejected.
- **Files/functions:** `src/demoapp/auth.py::require_admin`.
- **Resolution:** reject when `user.role != "admin"`.
- **Regression tests:** `tests/test_auth.py`.

## DEMO-003 — User cache stays stale after update

- **Severity:** MEDIUM
- **Type:** cache consistency
- **Reproduction:**
  1. Load a user through `UserCache.get("u1")`.
  2. Update the user through `UserCache.update(...)`.
  3. Read `UserCache.get("u1")` again.
- **Expected:** the updated user is returned.
- **Actual:** the pre-update user is returned because `update` writes a
  different key (`user:u1:v1`) than `get` reads (`user:u1`).
- **Files/functions:** `src/demoapp/cache.py::UserCache.update`.
- **Resolution:** invalidate/refresh the same key used by `get`.
- **Regression tests:** `tests/test_cache.py::test_cache_returns_updated_user`.
