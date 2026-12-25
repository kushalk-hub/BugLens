"""Review decision write path — persists human decisions for threshold retuning."""

from __future__ import annotations

import psycopg
from psycopg.rows import dict_row

from shared.enums.status import ReviewDecision


def record_review_decision(
    conn: psycopg.Connection,
    investigation_id: str,
    decision: ReviewDecision,
    reviewer: str,
    notes: str,
    policy_version: str,
) -> None:
    """
    Record a human review decision.

    This persists to the `review_decisions` table (declared in schema, never written before).
    Decisions feed threshold retuning.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO review_decisions (investigation_id, decision, reviewer, notes, policy_version)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (investigation_id) DO UPDATE SET
                decision = EXCLUDED.decision,
                reviewer = EXCLUDED.reviewer,
                notes = EXCLUDED.notes,
                policy_version = EXCLUDED.policy_version,
                decided_at = now()
            """,
            (investigation_id, decision.value, reviewer, notes, policy_version),
        )