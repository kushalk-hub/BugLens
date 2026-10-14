"""Build processed corpora and evaluation assets from downloaded datasets.

Sources
-------
* ``archive (10)/`` — Mozilla/Netscape bug reports (Description + Fixing_time + Severity).
* ``data/raw/swebench_lite/`` — SWE-bench Lite (issue text + gold patch + tests).

Outputs
-------
* ``data/processed/issues.csv``        full corpus in the ``Document`` column shape.
* ``database/seeds/seed_minimal.csv``  50-row curated subset (committed).
* ``data/duplicate_pairs.yaml``        evaluation pairs (query -> expected external id).
* ``data/sample_app.log``              synthetic server log for signature normalisation.

The script is deterministic and does not touch the database.
"""

from __future__ import annotations

import argparse
import csv
import random
import re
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

_DIFF_PATH = re.compile(r"^diff --git a/(.+?) b/", re.MULTILINE)
_WS = re.compile(r"\s+")

LOG_TEMPLATES = [
    ("ERROR", "checkout", "TypeError: {msg}", "shop/cart.py"),
    ("ERROR", "pricing", "KeyError: {key!r}", "shop/pricing.py"),
    ("WARNING", "inventory", "TimeoutError: inventory lookup exceeded {n}ms", "shop/inventory.py"),
    ("ERROR", "tax", "ValueError: invalid tax rate {rate}", "shop/tax.py"),
    ("CRITICAL", "payment", "PaymentError: gateway returned {n}", "shop/payment.py"),
    ("ERROR", "auth", "UnauthorizedError: missing session token", "shop/auth.py"),
]

LOG_MESSAGES = [
    "cannot read properties of None",
    "discount is not a number",
    "coupon code already applied",
    "quantity must be positive",
    "currency mismatch USD vs EUR",
    "cart is empty",
]


def _clean(text: str) -> str:
    return _WS.sub(" ", (text or "").strip())


def _extract_title(description: str, limit: int = 200) -> str:
    """Best-effort bug summary from a Mozilla bug description."""

    marker = "Additional Details"
    tail = description.split(marker, 1)[1] if marker in description else description
    candidates = [_clean(line) for line in tail.splitlines()]
    candidates = [line for line in candidates if len(line) >= 15]
    if candidates:
        return candidates[0][:limit]
    return _clean(description)[:limit] or "(untitled)"


def _read_archive(archive_dir: Path) -> list[dict[str, str]]:
    fix_path = archive_dir / "fix.csv"
    sev_path = archive_dir / "sev.csv"
    csv.field_size_limit(10**9)

    records: list[dict[str, str]] = []
    with open(fix_path, encoding="utf-8", errors="replace") as fix_f, open(
        sev_path, encoding="utf-8", errors="replace"
    ) as sev_f:
        fix_rows = csv.DictReader(fix_f)
        sev_rows = csv.DictReader(sev_f)
        for idx, (fix_row, sev_row) in enumerate(zip(fix_rows, sev_rows, strict=False)):
            description = fix_row.get("Description") or ""
            if not _clean(description):
                continue
            severity = _clean(sev_row.get("Severity") or "unknown")
            fixing_time = _clean(fix_row.get("Fixing_time") or "")
            body = (
                f"{description.strip()}\n\n"
                f"[Severity: {severity}]\n"
                f"[Fixing time seconds: {fixing_time}]\n"
                f"[Fix speed label: {_clean(fix_row.get('Label') or '')}]"
            )
            records.append(
                {
                    "source_type": "JIRA",
                    "external_id": f"MOZ-{idx}",
                    "title": _extract_title(description),
                    "body": body,
                    "source_url": "",
                    "affected_files": "",
                    "synthetic": "false",
                    "severity": severity,
                }
            )
    return records


def _read_swebench(raw_dir: Path) -> list[dict[str, str]]:
    try:
        import pyarrow.parquet as pq
        from huggingface_hub import hf_hub_download
    except ImportError as exc:  # pragma: no cover - dev environment only
        raise SystemExit(f"install pyarrow/huggingface_hub to import SWE-bench: {exc}") from exc

    records: list[dict[str, str]] = []
    for split in ("test", "dev"):
        filename = f"data/{split}-00000-of-00001.parquet"
        path = raw_dir / filename
        if not path.exists():
            path = Path(
                hf_hub_download(
                    repo_id="SWE-bench/SWE-bench_Lite",
                    filename=filename,
                    repo_type="dataset",
                    local_dir=str(raw_dir),
                )
            )
        table = pq.read_table(path)
        for row in table.to_pylist():
            statement = (row.get("problem_statement") or "").strip()
            if not statement:
                continue
            repo = row.get("repo") or ""
            base_commit = row.get("base_commit") or ""
            affected = _DIFF_PATH.findall(row.get("patch") or "")
            records.append(
                {
                    "source_type": "GITHUB_ISSUE",
                    "external_id": row.get("instance_id") or "",
                    "title": _extract_title(statement),
                    "body": statement,
                    "source_url": f"https://github.com/{repo}/commit/{base_commit}",
                    "affected_files": "|".join(dict.fromkeys(affected)),
                    "synthetic": "false",
                    "severity": row.get("difficulty") or "",
                }
            )
    return records


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in CSV_FIELDS})


def _write_duplicate_pairs(path: Path, rows: list[dict[str, str]], count: int, seed: int) -> int:
    rng = random.Random(seed)
    candidates = [row for row in rows if len(row["body"]) > 200]
    rng.shuffle(candidates)
    selected = candidates[:count]

    lines = [
        "# Duplicate / retrieval ground-truth pairs for evaluation.",
        "# query: text a user might submit; expected_external_id: document it should retrieve.",
        "# label: 'duplicate' means the expected document is a true match.",
        "pairs:",
    ]
    for row in selected:
        query = _clean(row["title"] + ". " + row["body"][:280])
        lines.append(f"  - query: {_yaml_str(query)}")
        lines.append(f"    expected_external_id: {_yaml_str(row['external_id'])}")
        lines.append("    label: duplicate")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(selected)


def _yaml_str(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _write_sample_log(path: Path, lines: int, seed: int) -> None:
    rng = random.Random(seed)
    rows = []
    for _ in range(lines):
        level, service, template, file_path = rng.choice(LOG_TEMPLATES)
        message = template.format(
            msg=rng.choice(LOG_MESSAGES),
            key=rng.choice(["total", "discount", "subtotal"]),
            n=rng.choice([1000, 2000, 3000, 500]),
            rate=rng.choice(["1.2", "abc", "NaN"]),
        )
        line_no = rng.randint(10, 240)
        hour, minute, second = rng.randint(0, 23), rng.randint(0, 59), rng.randint(0, 59)
        ts = f"2026-10-13T{hour:02d}:{minute:02d}:{second:02d}Z"
        rows.append(f"{ts} {level} [{service}] {message} at {file_path}:{line_no}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("archive (10)"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw/swebench_lite"))
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--seeds", type=Path, default=Path("database/seeds"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--minimal", type=int, default=50)
    parser.add_argument("--pairs", type=int, default=35)
    parser.add_argument("--log-lines", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    archive_rows = _read_archive(args.archive)
    swebench_rows = _read_swebench(args.raw)
    all_rows = archive_rows + swebench_rows

    issues_path = args.processed / "issues.csv"
    _write_csv(issues_path, all_rows)

    rng = random.Random(args.seed)
    swebench_quota = min(len(swebench_rows), max(1, args.minimal // 3))
    archive_quota = min(len(archive_rows), args.minimal - swebench_quota)
    sample = rng.sample(archive_rows, archive_quota) + rng.sample(swebench_rows, swebench_quota)
    rng.shuffle(sample)
    minimal_path = args.seeds / "seed_minimal.csv"
    _write_csv(minimal_path, sample)

    pairs = _write_duplicate_pairs(
        args.data / "duplicate_pairs.yaml", all_rows, args.pairs, args.seed
    )
    _write_sample_log(args.data / "sample_app.log", args.log_lines, args.seed)

    print(f"archive rows      : {len(archive_rows)}")
    print(f"swebench rows     : {len(swebench_rows)}")
    print(f"issues.csv        : {len(all_rows)} rows -> {issues_path}")
    print(f"seed_minimal.csv  : {len(sample)} rows -> {minimal_path}")
    print(f"duplicate_pairs   : {pairs} pairs -> {args.data / 'duplicate_pairs.yaml'}")
    print(f"sample_app.log    : {args.log_lines} lines -> {args.data / 'sample_app.log'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
