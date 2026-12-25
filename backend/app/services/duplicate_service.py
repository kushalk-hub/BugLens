"""Duplicate candidate review persistence (file-backed, lightweight)."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
STORE = ROOT / ".buglens" / "duplicate_reviews.json"
_LOCK = Lock()


def _load() -> dict[str, Any]:
    if not STORE.exists():
        return {"decisions": []}
    try:
        return json.loads(STORE.read_text(encoding="utf-8"))
    except Exception:
        return {"decisions": []}


def _save(data: dict[str, Any]) -> None:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_decisions(investigation_id: str | None = None) -> list[dict[str, Any]]:
    with _LOCK:
        data = _load()
        items = data.get("decisions", [])
        if investigation_id:
            items = [i for i in items if i.get("investigation_id") == investigation_id]
        return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)


def record_decision(payload: dict[str, Any]) -> dict[str, Any]:
    decision = {
        "id": f"dup-{int(datetime.now(UTC).timestamp()*1000)}",
        "investigation_id": payload.get("investigation_id"),
        "candidate_record_id": payload.get("candidate_record_id"),
        "candidate_title": payload.get("candidate_title"),
        "decision": str(payload.get("decision", "")).upper(),  # CONFIRMED_DUPLICATE / REJECTED / RELATED
        "reviewer": payload.get("reviewer") or "unknown",
        "notes": payload.get("notes") or "",
        "created_at": datetime.now(UTC).isoformat(),
    }
    if decision["decision"] not in {"CONFIRMED_DUPLICATE", "REJECTED", "RELATED"}:
        raise ValueError("decision must be CONFIRMED_DUPLICATE, REJECTED, or RELATED")
    with _LOCK:
        data = _load()
        data.setdefault("decisions", []).append(decision)
        _save(data)
    return decision
