# Crash Testing Report (Live HTTP / Separate Processes)

Generated: 2026-12-23T22:15:50.137882+00:00

## Environment

- CrashLab: separate FastAPI process on `http://127.0.0.1:8099` (real HTTP)
- BugLens: separate FastAPI process on `http://127.0.0.1:8000/api/v1` (real HTTP)
- Observability mode: simulated

## Summary

- Total scenarios: 20
- Failures detected: 18
- Investigations created: 20
- Duplicate checks (HTTP 200): 20
- Reports available: 0
- Project risk score: 32.5 (low)

## Scenario Results

### CRASH-001 - backend exception
- Title: User profile endpoint crashes on missing role field
- Endpoint: `GET /users/1`
- Expected: 200 user profile
- Actual: HTTP 500 in 74.84ms
- Body: `{"error": "KeyError", "message": "'role'", "path": "/users/1", "service": "crashlab", "timestamp": "2026-12-23T22:15:41.563961+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=d1eb5033-44ba-4fa6-a185-3bfa059ba677 create_status=201 polled=RUNNING

### CRASH-002 - backend exception
- Title: Checkout crashes when coupon code is unknown
- Endpoint: `POST /checkout`
- Expected: 200 checkout total
- Actual: HTTP 500 in 28.66ms
- Body: `{"error": "KeyError", "message": "'SAVE20'", "path": "/checkout", "service": "crashlab", "timestamp": "2026-12-23T22:15:41.938699+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=25f1c4db-9b7d-4efa-b7d8-1dfbe3026c41 create_status=201 polled=RUNNING

### CRASH-003 - backend type error
- Title: Checkout crashes with TypeError when quantity is missing
- Endpoint: `POST /checkout`
- Expected: 200 checkout total
- Actual: HTTP 500 in 29.16ms
- Body: `{"error": "TypeError", "message": "unsupported operand type(s) for /: 'float' and 'NoneType'", "path": "/checkout", "service": "crashlab", "timestamp": "2026-12-23T22:15:42.202432+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=aa7b29c3-0fe4-4d03-a980-a4a0159a52af create_status=201 polled=RUNNING

### CRASH-004 - invalid input
- Title: Export report crashes on unsupported format
- Endpoint: `GET /reports/export?format=pdf`
- Expected: 200 export
- Actual: HTTP 500 in 25.31ms
- Body: `{"error": "ValueError", "message": "Unsupported export format: pdf", "path": "/reports/export", "service": "crashlab", "timestamp": "2026-12-23T22:15:42.440246+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=83f06e97-67a6-4476-8ca6-e03078ae27a5 create_status=201 polled=RUNNING

### CRASH-005 - performance
- Title: Slow endpoint exceeds acceptable latency budget
- Endpoint: `GET /slow?delay_ms=1200`
- Expected: response under 300ms
- Actual: HTTP 200 in 1217.21ms
- Body: `{"ok": true, "delay_ms": 1200}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=97fa1367-12c2-435f-ac77-aa6680e6a2de create_status=201 polled=RUNNING

### CRASH-006 - database/dependency
- Title: DB order lookup fails with connection timeout
- Endpoint: `GET /db/orders/100`
- Expected: 200 order
- Actual: HTTP 500 in 6.15ms
- Body: `{"error": "RuntimeError", "message": "DB_CONNECTION_TIMEOUT: could not connect to postgres after 5000ms", "path": "/db/orders/100", "service": "crashlab", "timestamp": "2026-12-23T22:15:44.099461+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=3a4748cb-bced-4e1d-91b5-4530ed85d2df create_status=201 polled=RUNNING

### CRASH-007 - duplicate symptom
- Title: User profile endpoint crashes again (duplicate symptom)
- Endpoint: `GET /users/1`
- Expected: 200 user profile
- Actual: HTTP 500 in 30.93ms
- Body: `{"error": "KeyError", "message": "'role'", "path": "/users/1", "service": "crashlab", "timestamp": "2026-12-23T22:15:44.383182+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=640091ed-6dfc-4b50-8dde-7486d9dd4515 create_status=201 polled=RUNNING

### CRASH-008 - duplicate symptom
- Title: Checkout coupon crash repeats for SAVE20 (duplicate symptom)
- Endpoint: `POST /checkout`
- Expected: 200 checkout total
- Actual: HTTP 500 in 16.67ms
- Body: `{"error": "KeyError", "message": "'SAVE20'", "path": "/checkout", "service": "crashlab", "timestamp": "2026-12-23T22:15:44.616971+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=9f3ed21d-6594-4020-810d-9bc343ecba43 create_status=201 polled=RUNNING

### CRASH-009 - invalid input
- Title: Search crashes on empty query
- Endpoint: `GET /search?q=`
- Expected: 200 search results
- Actual: HTTP 500 in 5.79ms
- Body: `{"error": "ValueError", "message": "Search query must not be empty", "path": "/search", "service": "crashlab", "timestamp": "2026-12-23T22:15:44.837207+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=01cb2bc0-1a0e-4390-92e4-6f36680d3fb7 create_status=201 polled=RUNNING

### CRASH-010 - authentication
- Title: Login returns 401 for invalid credentials (auth failure case)
- Endpoint: `POST /login`
- Expected: 200 login token
- Actual: HTTP 401 in 16.25ms
- Body: `{"detail": "Invalid credentials for ada"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=3cc8430f-bac2-419b-a1db-c3b99ddcbe7c create_status=201 polled=RUNNING

### CRASH-011 - authentication/bug
- Title: Admin stats crashes when API key header is missing
- Endpoint: `GET /admin/stats`
- Expected: 403 without key / 200 with key
- Actual: HTTP 500 in 6.29ms
- Body: `{"error": "AttributeError", "message": "'NoneType' object has no attribute 'lower'", "path": "/admin/stats", "service": "crashlab", "timestamp": "2026-12-23T22:15:45.286508+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=2bdbc974-be0b-4639-90c3-2d633ef8104b create_status=201 polled=RUNNING

### CRASH-012 - backend exception
- Title: Invoice endpoint crashes for missing order
- Endpoint: `GET /orders/999/invoice`
- Expected: 200 invoice
- Actual: HTTP 500 in 22.83ms
- Body: `{"error": "KeyError", "message": "'999'", "path": "/orders/999/invoice", "service": "crashlab", "timestamp": "2026-12-23T22:15:45.523299+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=0cac8129-f997-4119-8481-5ef5d10f2899 create_status=201 polled=RUNNING

### CRASH-013 - dependency failure
- Title: Shipping quote fails when upstream dependency times out
- Endpoint: `GET /external/shipping`
- Expected: 200 shipping quote
- Actual: HTTP 500 in 23.88ms
- Body: `{"error": "ConnectionError", "message": "UPSTREAM_TIMEOUT: shipping provider did not respond within 3000ms", "path": "/external/shipping", "service": "crashlab", "timestamp": "2026-12-23T22:15:45.761957+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=16ff791d-5bdd-43c4-a8de-3f2626637bf7 create_status=201 polled=RUNNING

### CRASH-014 - data integrity/regression
- Title: Refund endpoint allows negative total (business logic regression)
- Endpoint: `POST /orders/100/refund`
- Expected: 200 refund with non-negative total
- Actual: HTTP 200 in 18.98ms
- Body: `{"order": {"id": "100", "user_id": "1", "total": -50.01, "coupon": "SAVE20", "quantity": null, "refunded": true}}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=5a682265-2975-43cd-84cd-94d366acfe15 create_status=201 polled=RUNNING

### CRASH-015 - config/feature flag
- Title: Feature flag lookup crashes for unknown flag
- Endpoint: `GET /feature/flag?name=missing_flag`
- Expected: 200 flag state
- Actual: HTTP 500 in 6.0ms
- Body: `{"error": "KeyError", "message": "'missing_flag'", "path": "/feature/flag", "service": "crashlab", "timestamp": "2026-12-23T22:15:46.220653+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=180141ec-3b7d-4e31-9b6d-5f77fa77ea84 create_status=201 polled=RUNNING

### CRASH-016 - frontend integration contract
- Title: Frontend user page breaks when API user is missing (404/KeyError)
- Endpoint: `GET /users/2`
- Expected: 200 user profile
- Actual: HTTP 500 in 31.73ms
- Body: `{"error": "KeyError", "message": "'2'", "path": "/users/2", "service": "crashlab", "timestamp": "2026-12-23T22:15:46.466936+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=1096f4e5-a113-45a2-818c-6518ef59a702 create_status=201 polled=RUNNING

### CRASH-017 - timeout/performance
- Title: Slow endpoint causes near-timeout latency
- Endpoint: `GET /slow?delay_ms=2500`
- Expected: response under 500ms
- Actual: HTTP 200 in 2518.59ms
- Body: `{"ok": true, "delay_ms": 2500}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=d57c90e9-27e2-4f83-b471-4aa46b38eb43 create_status=201 polled=RUNNING

### CRASH-018 - db/dependency
- Title: DB-backed order endpoint crashes instead of handling missing record
- Endpoint: `GET /db/orders/999`
- Expected: graceful not-found or order
- Actual: HTTP 500 in 9.72ms
- Body: `{"error": "RuntimeError", "message": "DB_CONNECTION_TIMEOUT: could not connect to postgres after 5000ms", "path": "/db/orders/999", "service": "crashlab", "timestamp": "2026-12-23T22:15:49.433023+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=1c55dfb3-e79e-436c-ad32-784a3a01625a create_status=201 polled=RUNNING

### CRASH-019 - duplicate symptom different endpoint
- Title: Invoice crashes due to missing currency field (similar schema bug)
- Endpoint: `GET /orders/100/invoice`
- Expected: 200 invoice
- Actual: HTTP 500 in 20.76ms
- Body: `{"error": "KeyError", "message": "'currency'", "path": "/orders/100/invoice", "service": "crashlab", "timestamp": "2026-12-23T22:15:49.677469+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=fff34a45-eb49-4811-b4a4-de2c2b89cae3 create_status=201 polled=RUNNING

### CRASH-020 - non-duplicate control
- Title: Health endpoint control case (no crash)
- Endpoint: `GET /health`
- Expected: 200 healthy
- Actual: HTTP 200 in 18.58ms
- Body: `{"status": "ok", "service": "crashlab", "version": "0.2.0", "time": "2026-12-23T22:15:49.908770+00:00"}`
- Duplicate check: likelihood=unknown candidates=0
- Investigation: id=d7c15be3-be51-4839-99f3-1e05a3a8c922 create_status=201 polled=RUNNING

## CrashLab Log Sample (real HTTP service logs)

```json
[
  {
    "ts": "2026-12-23T22:15:46.219651+00:00",
    "event": "http_exception",
    "method": "GET",
    "path": "/feature/flag",
    "error": "'missing_flag'",
    "type": "KeyError",
    "elapsed_ms": 1.13
  },
  {
    "ts": "2026-12-23T22:15:46.219651+00:00",
    "event": "unhandled_exception",
    "path": "http://127.0.0.1:8099/feature/flag?name=missing_flag",
    "error": "'missing_flag'",
    "type": "KeyError"
  },
  {
    "ts": "2026-12-23T22:15:46.465936+00:00",
    "event": "http_exception",
    "method": "GET",
    "path": "/users/2",
    "error": "'2'",
    "type": "KeyError",
    "elapsed_ms": 0.76
  },
  {
    "ts": "2026-12-23T22:15:46.466936+00:00",
    "event": "unhandled_exception",
    "path": "http://127.0.0.1:8099/users/2",
    "error": "'2'",
    "type": "KeyError"
  },
  {
    "ts": "2026-12-23T22:15:49.203132+00:00",
    "event": "http_request",
    "method": "GET",
    "path": "/slow",
    "status": 200,
    "elapsed_ms": 2502.69
  },
  {
    "ts": "2026-12-23T22:15:49.433023+00:00",
    "event": "http_exception",
    "method": "GET",
    "path": "/db/orders/999",
    "error": "DB_CONNECTION_TIMEOUT: could not connect to postgres after 5000ms",
    "type": "RuntimeError",
    "elapsed_ms": 1.34
  },
  {
    "ts": "2026-12-23T22:15:49.433023+00:00",
    "event": "unhandled_exception",
    "path": "http://127.0.0.1:8099/db/orders/999",
    "error": "DB_CONNECTION_TIMEOUT: could not connect to postgres after 5000ms",
    "type": "RuntimeError"
  },
  {
    "ts": "2026-12-23T22:15:49.676922+00:00",
    "event": "http_exception",
    "method": "GET",
    "path": "/orders/100/invoice",
    "error": "'currency'",
    "type": "KeyError",
    "elapsed_ms": 0.91
  },
  {
    "ts": "2026-12-23T22:15:49.677469+00:00",
    "event": "unhandled_exception",
    "path": "http://127.0.0.1:8099/orders/100/invoice",
    "error": "'currency'",
    "type": "KeyError"
  },
  {
    "ts": "2026-12-23T22:15:49.908770+00:00",
    "event": "http_request",
    "method": "GET",
    "path": "/health",
    "status": 200,
    "elapsed_ms": 0.66
  }
]
```

## Limitations

- Ran locally as separate processes (not Docker containers) in this environment; Docker compose service for CrashLab is provided.
- BugLens used in-memory repository and no live Postgres/pgvector index in this run; duplicate check degrades to unknown when index unavailable.
- Observability was simulated unless Prometheus/Loki configured.
- Fix verification/demo approval workflow not fully automated against CrashLab code patches in this run.
