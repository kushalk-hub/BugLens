"""Rebuild the processed issue corpus from its raw record blocks.

``data/processed/issues.csv`` was produced by joining the fields of each record
by hand, so a body that contains a double quote closes the quoted body field
early.  A CSV reader therefore sees 49,715 rows of which 16,966 are fragments
of a real body instead of a document, and 367 documents keep only the first
part of their body.

The file itself is not lossy: every record is a contiguous block of physical
lines that starts with a known source type and ends with the closing quote of
the body.  This script re-reads the file as those blocks, which recovers the
complete body of every record and emits a properly quoted CSV.

The original file is never modified; the repaired corpus is written next to it.

Usage:
    python scripts/repair_archive_csv.py \
        --in data/processed/issues.csv \
        --out data/processed/issues_repaired.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

SOURCE_TYPES = (
    "MANUAL",
    "JIRA",
    "GITHUB_ISSUE",
    "GITHUB_PR",
    "CONFLUENCE",
    "RCA",
)

START_RE = re.compile(r"^(?P<source_type>%s),(?P<external_id>[^,]*),(?P<rest>.*)$" % "|".join(SOURCE_TYPES))

FIELDS = (
    "source_type",
    "external_id",
    "title",
    "body",
    "source_url",
    "affected_files",
    "synthetic",
)

csv.field_size_limit(16 * 1024 * 1024)


class RepairError(RuntimeError):
    """Raised when a record block cannot be reconstructed."""


def _closing_quote(text: str, start: int) -> int:
    """Return the index of the quote that closes the field opened before ``start``.

    Doubled quotes (``""``) are treated as an escaped quote.
    """

    index = start
    while index < len(text):
        char = text[index]
        if char != '"':
            index += 1
            continue
        if index + 1 < len(text) and text[index + 1] == '"':
            index += 2
            continue
        return index
    raise RepairError("unterminated quoted field")


def _title_and_body_start(rest: str) -> tuple[str, int, bool]:
    """Split the remainder of a record line into its title and body offset.

    ``rest`` is everything after ``<source_type>,<external_id>,``.  The title is
    either quoted (the properly written GitHub rows) or bare (the manually
    joined JIRA rows), and the body always follows the title inside quotes.

    The third element of the result says whether the row was written by a
    proper CSV writer: only those rows escaped the quotes inside the body.
    """

    if rest.startswith('"'):
        close = _closing_quote(rest, 1)
        title = rest[1:close].replace('""', '"')
        after = rest[close + 1 :]
        if not after.startswith(","):
            raise RepairError(f"expected a comma after the quoted title: {rest[:80]!r}")
        after = after[1:]
        if not after.startswith('"'):
            raise RepairError(f"expected a quoted body after the title: {rest[:80]!r}")
        return title, len(rest) - len(after) + 1, True

    marker = rest.find(',"')
    if marker == -1:
        raise RepairError(f"no body found after the title: {rest[:80]!r}")
    return rest[:marker], marker + 2, False


def _split_trailing(tail: str) -> tuple[str, str, str]:
    """Split the fields that follow the closing quote of the body.

    The tail always starts with the separator that ends the body field, so the
    first element is empty.  The next three are the source url, the affected
    files and the synthetic flag; the writer kept the trailing columns of the
    original record, so more of them may follow.
    """

    parts = tail.split(",")
    parts += [""] * (4 - len(parts))
    source_url, affected_files, synthetic = parts[1], parts[2], parts[3]
    return source_url.strip(), affected_files.strip(), synthetic.strip().upper()


def parse_blocks(lines: list[str]) -> list[dict[str, str]]:
    """Reconstruct every record of the raw file.

    The records are delimited by the lines that start with a known source type;
    each record owns every physical line up to the next such line.
    """

    starts = [index for index, line in enumerate(lines) if START_RE.match(line)]
    if not starts:
        raise RepairError("no records found")

    records: list[dict[str, str]] = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        block = lines[start:end]
        while block and not block[-1].strip():
            block.pop()
        head = START_RE.match(block[0])
        assert head is not None

        title, body_start, _quoted_title = _title_and_body_start(head.group("rest"))
        prefix_len = len(head.group("source_type")) + 1 + len(head.group("external_id")) + 1
        body_start += prefix_len
        # Only the GitHub rows were written by a CSV writer, so only they
        # escaped the quotes inside the body.  The JIRA rows were joined by
        # hand, and their quotes are literal text that must be kept as it is.
        proper_csv = head.group("source_type").startswith("GITHUB")
        last = block[-1]
        close = last.rfind('"')
        if close == -1:
            raise RepairError(
                f"record {head.group('external_id')} does not close its body: {last[:80]!r}"
            )
        body = block[0][body_start:]
        if len(block) > 1:
            body = "\n".join([body, *block[1:-1], last[:close]])
        else:
            body = body[: close - body_start]
        if proper_csv:
            body = body.replace('""', '"')

        source_url, affected_files, synthetic = _split_trailing(last[close + 1 :])
        records.append(
            {
                "source_type": head.group("source_type"),
                "external_id": head.group("external_id").strip(),
                "title": title.strip(),
                "body": body.strip(),
                "source_url": source_url,
                "affected_files": affected_files,
                "synthetic": synthetic if synthetic in {"TRUE", "FALSE"} else "FALSE",
            }
        )
    return records


def validate(records: list[dict[str, str]]) -> dict[str, object]:
    """Check the rebuilt records and return a short report."""

    problems: list[str] = []
    seen: set[str] = set()
    for record in records:
        key = f"{record['source_type']}:{record['external_id']}"
        if key in seen:
            problems.append(f"duplicate external id {key}")
        seen.add(key)
        if not record["title"]:
            problems.append(f"empty title for {key}")
        if not record["body"]:
            problems.append(f"empty body for {key}")
        if record["source_type"] not in SOURCE_TYPES:
            problems.append(f"unknown source type for {key}")
        if record["synthetic"] not in {"TRUE", "FALSE"}:
            problems.append(f"invalid synthetic flag {record['synthetic']!r} for {key}")

    return {
        "records": len(records),
        "source_types": dict(Counter(r["source_type"] for r in records)),
        "synthetic_flags": dict(Counter(r["synthetic"] for r in records)),
        "problems": problems[:20],
        "problem_count": len(problems),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", default="data/processed/issues.csv")
    parser.add_argument("--out", dest="target", default="data/processed/issues_repaired.csv")
    parser.add_argument("--report", dest="report", default=None)
    args = parser.parse_args(argv)

    source = Path(args.source)
    target = Path(args.target)
    with source.open("r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    records = parse_blocks(text.split("\n"))

    report = validate(records)
    if report["problem_count"]:
        print(f"repair failed: {report['problem_count']} problem(s)", file=sys.stderr)
        for problem in report["problems"]:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)

    report["output"] = str(target)
    report["input"] = str(source)
    print(
        f"rebuilt {report['records']} records from {source} -> {target} "
        f"({report['source_types']})"
    )
    if args.report:
        Path(args.report).write_text(str(report), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
