#!/usr/bin/env python3
"""Check source manifest structure and duplicates; no network requests."""
import csv
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

def main():
    root = Path(__file__).resolve().parent
    with (root / "sources.tsv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    required = {"category", "university", "title", "url", "kind"}
    if not rows or set(rows[0]) != required:
        raise SystemExit("Invalid or empty manifest")
    seen = set()
    for i, row in enumerate(rows, 2):
        if any(not row.get(k) for k in required):
            raise SystemExit(f"Missing field at line {i}")
        u = urlsplit(row["url"])
        if u.scheme not in {"https", "http"} or not u.netloc:
            raise SystemExit(f"Invalid URL at line {i}")
        if row["url"] in seen:
            raise SystemExit(f"Duplicate URL at line {i}")
        seen.add(row["url"])
        if row["kind"] not in {"document", "archive", "link"}:
            raise SystemExit(f"Unknown kind at line {i}")
    print(f"{len(rows)} unique entries")
    for cat, count in sorted(Counter(r["category"] for r in rows).items()):
        print(cat, count)

if __name__ == "__main__":
    main()
