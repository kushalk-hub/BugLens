"""Generate the BugLens full synthetic bug set (500 rows).

Deterministic (seeded). Emits both a JSON seed (consumed by
``scripts/load_seeds.py`` / ``retrieval.indexing.loader``) and a CSV mirror.
All rows are ``synthetic = true`` and reference files under ``sample_repo/``.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

CSV_FIELDS = [
    "source_type",
    "external_id",
    "title",
    "body",
    "source_url",
    "affected_files",
    "synthetic",
]

SOURCE_TYPES = ["RCA", "JIRA", "GITHUB_ISSUE", "GITHUB_PR", "CONFLUENCE"]

COMPONENTS = [
    ("checkout", "shop/cart.py"),
    ("pricing", "shop/pricing.py"),
    ("tax", "shop/tax.py"),
    ("inventory", "shop/inventory.py"),
    ("payment", "shop/payment.py"),
    ("auth", "shop/auth.py"),
    ("shipping", "shop/shipping.py"),
    ("orders", "shop/orders.py"),
]

SYMPTOMS = [
    "Totals were higher than expected",
    "The request failed with a 500 error",
    "Values were silently rounded incorrectly",
    "The operation timed out under load",
    "A required field was treated as missing",
    "Duplicate entries appeared after a retry",
    "The total did not match the sum of line items",
]

ROOT_CAUSES = [
    "The coupon was applied before the discount instead of after it",
    "A blocking network call ran without a timeout",
    "A required field was assumed present but was None",
    "Rounding was applied per line instead of once at the total",
    "A stale cached value was read after an update",
    "The retry path did not deduplicate requests",
]

RESOLUTIONS = [
    "Compute on the discounted amount",
    "Add an explicit timeout and a bounded retry",
    "Validate the field before use",
    "Round once at the order total",
    "Use a deterministic ordering for promotion steps",
    "Make the operation idempotent",
]

DETECTIONS = [
    "A unit test combining a discount and a coupon failed",
    "A load test observed p99 latency spikes",
    "A unit test combining a retry and a duplicate insert failed",
    "A golden test comparing multi-item totals failed",
    "A unit test for an empty cart failed",
]

PREVENTIONS = [
    "Add order-of-operations tests for promotions",
    "Add a load test asserting p99 latency",
    "Add property-based tests for rounding",
    "Add an idempotency test for retries",
]


def build_row(rng: random.Random, index: int) -> dict[str, str]:
    name, file_path = rng.choice(COMPONENTS)
    symptom = rng.choice(SYMPTOMS)
    cause = rng.choice(ROOT_CAUSES)
    resolution = rng.choice(RESOLUTIONS)
    source_type = rng.choice(SOURCE_TYPES)
    external_id = f"SYN-{1000 + index}"
    title = f"[SYN] {name}: {symptom.lower()}"
    body = (
        f"Symptom: {symptom} in the {name} flow.\n"
        f"Root cause: {cause}.\n"
        f"Affected files and functions: {file_path}.\n"
        f"Fix: {resolution}.\n"
        f"How it was detected: {rng.choice(DETECTIONS)}.\n"
        f"Prevention: {rng.choice(PREVENTIONS)}."
    )
    if source_type == "CONFLUENCE":
        source_url = f"confluence://SYN/{external_id}"
    elif source_type == "GITHUB_ISSUE":
        source_url = f"https://github.com/example/shop/issues/{1000 + index}"
    elif source_type == "GITHUB_PR":
        source_url = f"https://github.com/example/shop/pull/{1000 + index}"
    elif source_type == "JIRA":
        source_url = f"https://example.atlassian.net/browse/SYN-{1000 + index}"
    else:
        source_url = f"confluence://RCA/{external_id}"
    return {
        "source_type": source_type,
        "external_id": external_id,
        "title": title,
        "body": body,
        "source_url": source_url,
        "affected_files": file_path,
        "synthetic": "true",
    }


def build_rows(count: int, seed: int) -> list[dict[str, str]]:
    rng = random.Random(seed)
    return [build_row(rng, index) for index in range(count)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--json-out", type=Path, default=Path("database/seeds/seed_documents_full.json")
    )
    parser.add_argument(
        "--csv-out", type=Path, default=Path("data/processed/generated_bugs.csv")
    )
    args = parser.parse_args()

    rows = build_rows(args.count, args.seed)

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    json_rows = [
        {
            **{key: row[key] for key in CSV_FIELDS},
            "affected_files": [row["affected_files"]] if row["affected_files"] else [],
        }
        for row in rows
    ]
    args.json_out.write_text(json.dumps(json_rows, indent=2), encoding="utf-8")

    args.csv_out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.csv_out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"generated {len(rows)} synthetic bug rows -> {args.json_out} and {args.csv_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
