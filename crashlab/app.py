"""CrashLab - intentionally buggy demo web API for BugLens crash testing.

Run standalone:
  uvicorn crashlab.app:app --host 0.0.0.0 --port 8099

This app is intentionally unsafe/buggy in controlled ways to generate REAL HTTP failures,
stack traces, and logs for BugLens investigation demos.
"""
from __future__ import annotations

import logging
import os
import time
from collections import deque
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("crashlab")

app = FastAPI(title="CrashLab", version="0.2.0")

# in-memory "db"
USERS = {"1": {"id": "1", "name": "Ada", "plan": "pro", "email": "ada@example.com"}}
ORDERS = {"100": {"id": "100", "user_id": "1", "total": 49.99, "coupon": "SAVE20", "quantity": None}}
EVENT_LOG: deque[dict[str, Any]] = deque(maxlen=500)


def _log(event: str, **fields: Any) -> None:
    entry = {"ts": datetime.now(UTC).isoformat(), "event": event, **fields}
    EVENT_LOG.append(entry)
    logger.info("%s %s", event, {k: v for k, v in fields.items() if k != "stack"})


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        _log("http_request", method=request.method, path=request.url.path, status=response.status_code, elapsed_ms=elapsed)
        return response
    except Exception as exc:
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        _log("http_exception", method=request.method, path=request.url.path, error=str(exc), type=exc.__class__.__name__, elapsed_ms=elapsed)
        raise


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # return real 500 payload with error details for demo capture
    _log("unhandled_exception", path=str(request.url), error=str(exc), type=exc.__class__.__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": exc.__class__.__name__,
            "message": str(exc),
            "path": str(request.url.path),
            "service": "crashlab",
            "timestamp": datetime.now(UTC).isoformat(),
        },
    )


class CheckoutRequest(BaseModel):
    user_id: str
    order_id: str
    coupon_code: str | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "crashlab", "version": "0.2.0", "time": datetime.now(UTC).isoformat()}


@app.get("/logs")
def logs(limit: int = 50):
    return {"items": list(EVENT_LOG)[-max(1, min(limit, 500)):]}


@app.get("/users/{user_id}")
def get_user(user_id: str):
    # BUG: missing key returns KeyError -> 500 (unhandled)
    return {"user": USERS[user_id], "role": USERS[user_id]["role"]}  # role does not exist


@app.post("/checkout")
def checkout(payload: CheckoutRequest):
    # BUG: assumes coupon rate exists and divides incorrectly; also None handling bug
    order = ORDERS.get(payload.order_id)
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    user = USERS[payload.user_id]  # KeyError if missing
    discount = 0
    if payload.coupon_code:
        # BUG: coupon lookup missing, causes KeyError
        rates = {"SAVE10": 0.10}
        discount = rates[payload.coupon_code]  # SAVE20 not in map -> KeyError
    total = order["total"] * (1 - discount)
    # BUG: negative/zero guard missing for quantity; simulate calc error
    qty = order.get("quantity")  # None
    per_item = total / qty  # TypeError: unsupported operand
    return {"user": user["name"], "total": total, "per_item": per_item}


@app.get("/reports/export")
def export_report(format: str = "csv"):
    # BUG: unsupported format causes ValueError
    if format not in {"csv"}:
        raise ValueError(f"Unsupported export format: {format}")
    return {"ok": True}


@app.get("/slow")
def slow_endpoint(delay_ms: int = 2000):
    # Performance bug: unbounded sleep
    time.sleep(min(delay_ms, 5000) / 1000)
    return {"ok": True, "delay_ms": delay_ms}


@app.get("/db/orders/{order_id}")
def db_order(order_id: str):
    # BUG: simulated DB connection failure
    raise RuntimeError("DB_CONNECTION_TIMEOUT: could not connect to postgres after 5000ms")


@app.get("/search")
def search(q: str = ""):
    # BUG: empty query causes unhandled branch
    if not q.strip():
        raise ValueError("Search query must not be empty")
    return {"results": [u for u in USERS.values() if q.lower() in u["name"].lower()]}


@app.post("/login")
def login(payload: LoginRequest):
    # BUG: insecure/fragile auth logic
    if payload.username == "ada" and payload.password == "password123":
        return {"token": "demo-token", "user": payload.username}
    # BUG: leaks detail / inconsistent behavior
    raise HTTPException(status_code=401, detail=f"Invalid credentials for {payload.username}")


@app.get("/admin/stats")
def admin_stats(x_api_key: str | None = Header(default=None)):
    # BUG: missing auth check bypasses? actually crashes on None comparison misuse
    if x_api_key.lower() != "secret-admin-key":  # type: ignore[union-attr]
        raise HTTPException(status_code=403, detail="forbidden")
    return {"users": len(USERS), "orders": len(ORDERS)}


@app.get("/orders/{order_id}/invoice")
def invoice(order_id: str):
    order = ORDERS[order_id]  # KeyError when missing
    # BUG: format assumption
    return {"invoice_id": f"INV-{order_id}", "amount": f"${order['total']:.2f}", "currency": order["currency"]}


@app.get("/external/shipping")
def shipping_quote():
    # dependency failure
    raise ConnectionError("UPSTREAM_TIMEOUT: shipping provider did not respond within 3000ms")


@app.post("/orders/{order_id}/refund")
def refund(order_id: str):
    order = ORDERS.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    # BUG: double refund / negative balance not guarded
    order["refunded"] = True
    order["total"] = order["total"] - 100  # can go negative
    return {"order": order}


@app.get("/feature/flag")
def feature_flag(name: str = ""):
    flags = {"new_checkout": False}
    # BUG: missing flag returns KeyError
    return {"name": name, "enabled": flags[name]}
