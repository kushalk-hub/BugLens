"""Serve crash testing artifacts produced by scripts."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter()
ROOT = Path(__file__).resolve().parents[4]


@router.get("/crash-testing/results")
def crash_testing_results() -> dict:
    for name in ["live_crashlab_results.json", "crash_test_results.json"]:
        p = ROOT / "reports" / name
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                data["_source_file"] = str(p.name)
                return data
            except Exception:
                continue
    return {"available": False, "message": "No crash test results found. Run scripts/run_live_crashlab_validation.py."}
