"""Parse JUnit XML output for per-test outcomes."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

from shared.api_contracts.models import TestOutcomeDetail


def parse_junit_xml(path: str) -> list[TestOutcomeDetail]:
    """Parse a JUnit XML file and return per-test outcomes."""
    tree = ET.parse(path)
    root = tree.getroot()
    outcomes: list[TestOutcomeDetail] = []

    for testcase in root.iter("testcase"):
        classname = testcase.get("classname", "")
        name = testcase.get("name", "")
        time_str = testcase.get("time", "0")

        # Build node_id in pytest format: classname::name
        if classname:
            node_id = f"{classname}::{name}"
        else:
            node_id = name

        # Determine status
        status = "passed"
        message = None
        for child in testcase:
            if child.tag == "failure":
                status = "failed"
                message = child.get("message") or child.text
            elif child.tag == "error":
                status = "error"
                message = child.get("message") or child.text
            elif child.tag == "skipped":
                status = "skipped"
                message = child.get("message") or child.text

        # Parse duration
        try:
            duration_ms = int(float(time_str) * 1000)
        except (ValueError, TypeError):
            duration_ms = None

        outcomes.append(TestOutcomeDetail(
            node_id=node_id,
            status=status,
            duration_ms=duration_ms,
            message=message,
        ))

    return outcomes