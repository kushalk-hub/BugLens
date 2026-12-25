"""Generate long-form synthetic Confluence and RCA pages from the bundle.

The bundle ships short ``Label: value`` pages. This script re-renders them as
long, sectioned Markdown pages (20+ sections for the troubleshooting guide,
15+ for the RCA) in which every statement is derived from the recorded fields
of the bug, its comments, its logs, its resolution and its investigation.

Output (deterministic — the same input always produces the same file):

* ``data/synthetic_generated/confluence_documents.csv``
* ``data/synthetic_generated/rca_documents.csv``

Usage::

    python scripts/generate_synthetic_docs.py --bundle-dir buglens_synthetic_retrieval_csv/buglens_synthetic_csv
    python scripts/generate_synthetic_docs.py --check     # verify the files are current
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retrieval.synthetic.render import render_confluence, render_rca  # noqa: E402
from retrieval.synthetic.validation import validate_document  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUNDLE = REPO_ROOT / "buglens_synthetic_retrieval_csv" / "buglens_synthetic_csv"
DEFAULT_OUT = REPO_ROOT / "data" / "synthetic_generated"

CONFLUENCE_COLUMNS = [
    "document_id",
    "related_bug_id",
    "title",
    "content",
    "document_type",
    "source",
    "source_url",
    "author",
    "created_at",
    "data_origin",
]

RCA_COLUMNS = CONFLUENCE_COLUMNS + ["verification_status"]

REQUIRED_CONFLUENCE_SECTIONS = (
    "Purpose",
    "Scope and Affected Component",
    "Environment and Runtime",
    "Severity and Priority",
    "Symptoms",
    "Error Signature",
    "Stack Trace",
    "Reproduction Steps",
    "Expected and Actual Behaviour",
    "Impact Assessment",
    "Diagnostic Steps",
    "Observed Log Evidence",
    "Discussion Timeline",
    "Candidate Root Cause",
    "Remediation Guidance",
    "Verification Checklist",
    "Affected Services and Interfaces",
    "Prevention",
    "Contributing Factors",
    "Lessons Learned",
    "Notes and Limitations",
)

REQUIRED_RCA_SECTIONS = (
    "Problem",
    "Observed Error",
    "Environment and Scope",
    "Impact",
    "Investigation Timeline",
    "Evidence Reviewed",
    "Root Cause",
    "Contributing Factors",
    "Resolution",
    "Affected Component and Services",
    "Verification",
    "Prevention",
    "Lessons Learned",
    "Related Records",
    "Evidence Status and Limitations",
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _group_by_bug(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row.get("bug_id", "")].append(row)
    return grouped


def _write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def build_documents(bundle_dir: Path) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    """Render both document sets. Returns ``(confluence, rca, errors)``."""

    bugs = _read_csv(bundle_dir / "bugs.csv")
    comments = _group_by_bug(_read_csv(bundle_dir / "bug_comments.csv"))
    logs = _group_by_bug(_read_csv(bundle_dir / "bug_logs.csv"))
    resolutions = {
        row["bug_id"]: row for row in _read_csv(bundle_dir / "bug_resolutions.csv")
    }
    investigations = {
        row["bug_id"]: row for row in _read_csv(bundle_dir / "bug_investigations.csv")
    }

    confluence: list[dict[str, str]] = []
    rca: list[dict[str, str]] = []
    errors: list[str] = []

    for bug in bugs:
        bug_id = bug.get("bug_id", "")
        suffix = bug_id.split("-")[-1]
        bug_comments = comments.get(bug_id, [])
        bug_logs = logs.get(bug_id, [])
        resolution = resolutions.get(bug_id)
        investigation = investigations.get(bug_id)

        context = dict(bug)
        context["confluence_document_id"] = f"CONF-{suffix}"
        context["rca_document_id"] = f"RCA-{suffix}"

        conf_title, conf_content = render_confluence(
            context, bug_comments, bug_logs, resolution, investigation
        )
        conf_result = validate_document(
            f"CONF-{suffix}",
            conf_title,
            conf_content,
            required_headings=REQUIRED_CONFLUENCE_SECTIONS,
            min_sections=22,
        )
        if not conf_result.ok:
            errors.extend(f"CONF-{suffix}: {message}" for message in conf_result.errors)

        confluence.append(
            {
                "document_id": f"CONF-{suffix}",
                "related_bug_id": bug_id,
                "title": conf_title,
                "content": conf_content,
                "document_type": "CONFLUENCE",
                "source": f"synthetic://buglens/confluence/CONF-{suffix}",
                "source_url": f"synthetic://buglens/confluence/CONF-{suffix}",
                "author": "Synthetic Knowledge Generator",
                "created_at": bug.get("created_at", ""),
                "data_origin": "synthetic",
            }
        )

        rca_title, rca_content = render_rca(
            context, bug_comments, bug_logs, resolution, investigation
        )
        rca_result = validate_document(
            f"RCA-{suffix}",
            rca_title,
            rca_content,
            required_headings=REQUIRED_RCA_SECTIONS,
            min_sections=16,
        )
        if not rca_result.ok:
            errors.extend(f"RCA-{suffix}: {message}" for message in rca_result.errors)

        rca.append(
            {
                "document_id": f"RCA-{suffix}",
                "related_bug_id": bug_id,
                "title": rca_title,
                "content": rca_content,
                "document_type": "RCA",
                "source": f"synthetic://buglens/rca/RCA-{suffix}",
                "source_url": f"synthetic://buglens/rca/RCA-{suffix}",
                "author": "Synthetic RCA Generator",
                "created_at": bug.get("created_at", ""),
                "data_origin": "synthetic",
                "verification_status": "synthetic_example",
            }
        )

    return confluence, rca, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="do not write; exit non-zero if the generated files are missing or stale",
    )
    args = parser.parse_args()

    if not args.bundle_dir.is_dir():
        print(f"bundle directory not found: {args.bundle_dir}")
        return 2

    confluence, rca, errors = build_documents(args.bundle_dir)

    conf_path = args.out_dir / "confluence_documents.csv"
    rca_path = args.out_dir / "rca_documents.csv"

    if args.check:
        stale = []
        for path, rows, columns in (
            (conf_path, confluence, CONFLUENCE_COLUMNS),
            (rca_path, rca, RCA_COLUMNS),
        ):
            if not path.exists():
                stale.append(f"{path} is missing")
                continue
            existing = _read_csv(path)
            if existing != rows:
                stale.append(f"{path} is stale")
        for message in stale:
            print(message)
        if stale:
            return 1
        print("generated documents are up to date")
        return 0

    _write_csv(conf_path, CONFLUENCE_COLUMNS, confluence)
    _write_csv(rca_path, RCA_COLUMNS, rca)

    def _stats(rows: list[dict[str, str]], label: str) -> None:
        from retrieval.synthetic.validation import count_words, section_headings

        words = [count_words(row["content"]) for row in rows]
        sections = [len(section_headings(row["content"])) for row in rows]
        print(
            f"{label}: {len(rows)} documents | "
            f"words min/median/max = {min(words)}/{sorted(words)[len(words) // 2]}/{max(words)} | "
            f"sections min/max = {min(sections)}/{max(sections)}"
        )

    _stats(confluence, "confluence")
    _stats(rca, "rca      ")
    print(f"written: {conf_path}")
    print(f"written: {rca_path}")

    if errors:
        print()
        print(f"validation errors: {len(errors)}")
        for message in errors[:20]:
            print(f"  {message}")
        if len(errors) > 20:
            print(f"  ... {len(errors) - 20} more")
        return 1

    print("validation: all documents passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
