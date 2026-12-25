"""Duplicate candidate review persistence.

Primary: PostgreSQL (durable audit). If PostgreSQL is unavailable, callers should
surface an honest service-unavailable error (no fake persistence).
Legacy JSON decisions are imported once when DB is available.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.core.database import connection

ROOT = Path(__file__).resolve().parents[3]
LEGACY_STORE = ROOT / ".buglens" / "duplicate_reviews.json"


def _db_available() -> bool:
    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return True
    except Exception:
        return False


def _ensure_table() -> None:
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS duplicate_review_decisions (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    investigation_id uuid REFERENCES investigations(id) ON DELETE SET NULL,
                    candidate_record_id text NOT NULL,
                    candidate_title text,
                    decision text NOT NULL CHECK (decision IN ('CONFIRMED_DUPLICATE', 'RELATED', 'REJECTED')),
                    reviewer text NOT NULL,
                    notes text,
                    created_at timestamptz NOT NULL DEFAULT now()
                )
                """
            )
        conn.commit()


def _maybe_import_legacy(cur) -> None:
    cur.execute("SELECT COUNT(*) FROM duplicate_review_decisions")
    count = int(cur.fetchone()[0] or 0)
    if count > 0 or not LEGACY_STORE.exists():
        return
    try:
        data = json.loads(LEGACY_STORE.read_text(encoding="utf-8"))
    except Exception:
        return
    for item in data.get("decisions", []):
        decision = str(item.get("decision", "")).upper()
        if decision not in {"CONFIRMED_DUPLICATE", "RELATED", "REJECTED"}:
            continue
        cur.execute(
            """
            INSERT INTO duplicate_review_decisions
                (investigation_id, candidate_record_id, candidate_title, decision, reviewer, notes, created_at)
            VALUES (%s::uuid, %s, %s, %s, %s, %s, COALESCE(%s::timestamptz, now()))
            ON CONFLICT DO NOTHING
            """,
            (
                item.get("investigation_id"),
                str(item.get("candidate_record_id") or "unknown"),
                item.get("candidate_title"),
                decision,
                str(item.get("reviewer") or "unknown"),
                item.get("notes") or "",
                item.get("created_at"),
            ),
        )


def list_decisions(investigation_id: str | None = None) -> list[dict[str, Any]]:
    _ensure_table()
    with connection() as conn:
        with conn.cursor() as cur:
            _maybe_import_legacy(cur)
            if investigation_id:
                cur.execute(
                    """
                    SELECT id::text, investigation_id::text, candidate_record_id, candidate_title, decision, reviewer, notes, created_at
                    FROM duplicate_review_decisions
                    WHERE investigation_id = %s::uuid
                    ORDER BY created_at DESC
                    """,
                    (investigation_id,),
                )
            else:
                cur.execute(
                    """
                    SELECT id::text, investigation_id::text, candidate_record_id, candidate_title, decision, reviewer, notes, created_at
                    FROM duplicate_review_decisions
                    ORDER BY created_at DESC
                    LIMIT 200
                    """
                )
            rows = cur.fetchall()
        conn.commit()
    return [
        {
            "id": r[0],
            "investigation_id": r[1],
            "candidate_record_id": r[2],
            "candidate_title": r[3],
            "decision": r[4],
            "reviewer": r[5],
            "notes": r[6],
            "created_at": r[7].isoformat() if hasattr(r[7], "isoformat") else r[7],
        }
        for r in rows
    ]


def record_decision(payload: dict[str, Any]) -> dict[str, Any]:
    decision = str(payload.get("decision", "")).upper()
    if decision not in {"CONFIRMED_DUPLICATE", "REJECTED", "RELATED"}:
        raise ValueError("decision must be CONFIRMED_DUPLICATE, REJECTED, or RELATED")
    _ensure_table()
    with connection() as conn:
        with conn.cursor() as cur:
            _maybe_import_legacy(cur)
            cur.execute(
                """
                INSERT INTO duplicate_review_decisions
                    (investigation_id, candidate_record_id, candidate_title, decision, reviewer, notes)
                VALUES (%s::uuid, %s, %s, %s, %s, %s)
                RETURNING id::text, investigation_id::text, candidate_record_id, candidate_title, decision, reviewer, notes, created_at
                """,
                (
                    payload.get("investigation_id"),
                    str(payload.get("candidate_record_id") or "unknown"),
                    payload.get("candidate_title"),
                    decision,
                    str(payload.get("reviewer") or "unknown"),
                    payload.get("notes") or "",
                ),
            )
            r = cur.fetchone()
        conn.commit()
    return {
        "id": r[0],
        "investigation_id": r[1],
        "candidate_record_id": r[2],
        "candidate_title": r[3],
        "decision": r[4],
        "reviewer": r[5],
        "notes": r[6],
        "created_at": r[7].isoformat() if hasattr(r[7], "isoformat") else r[7],
    }
