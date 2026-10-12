# shared/errors

Consistent error codes and the common exception type.

Files:
- `codes.py` — `ErrorCode` enum + `ERROR_HTTP_STATUS` mapping.
- `exceptions.py` — `BugLensError(code, message, details, http_status)` with `to_dict()`.
- `__init__.py` — re-exports.

Rules:
- Modules raise `BugLensError` for expected failures.
- The backend registers one handler that renders the error envelope.
- Never expose stack traces or secrets to clients.

Owned by: all members.
