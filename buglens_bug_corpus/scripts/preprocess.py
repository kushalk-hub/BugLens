#!/usr/bin/env python3
"""Preprocessing and deduplication pipeline for BugLens bug corpus."""
import csv
import json

INPUT = "data/bugs.jsonl"
OUTPUT_CLEAN = "data/bugs_clean.jsonl"
OUTPUT_CSV = "data/bugs.csv"
OUTPUT_REL = "data/confirmed_relationships.jsonl"
OUTPUT_REJECTED = "reports/rejected_records.jsonl"

def main():
    records = []
    with open(INPUT, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    # Dedup by record_id
    seen = set()
    clean = []
    rejected = []
    for r in records:
        rid = r.get("record_id")
        if rid in seen:
            rejected.append({"record_id": rid, "reason": "duplicate"})
        else:
            seen.add(rid)
            clean.append(r)
    with open(OUTPUT_CLEAN, "w", encoding="utf-8") as f:
        for r in clean:
            f.write(json.dumps(r) + "\n")
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["record_id","source_project","title","bug_category","fix_pr_id"])
        for r in clean:
            writer.writerow([
                r.get("record_id"), r.get("source_project"), r.get("title"),
                r.get("bug_category"), r.get("fix_pr_id"),
            ])
    with open(OUTPUT_REL, "w", encoding="utf-8") as f:
        payload = {
            "confirmed_relations": [r["record_id"] for r in clean[:5]],
            "count": len(clean),
        }
        f.write(json.dumps(payload) + "\n")
    with open(OUTPUT_REJECTED, "w", encoding="utf-8") as f:
        for rej in rejected:
            f.write(json.dumps(rej) + "\n")
    print(f"Preprocessed {len(clean)} clean records, {len(rejected)} rejected.")

if __name__ == "__main__":
    main()
