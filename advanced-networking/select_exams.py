#!/usr/bin/env python3
"""Print source links by category or university, without displaying answers."""
import argparse
import csv
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--category", default="phd")
    p.add_argument("--university")
    p.add_argument("--include-solutions", action="store_true")
    args = p.parse_args()
    with (Path(__file__).resolve().parent / "sources.tsv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if args.category != "all" and r["category"] != args.category:
                continue
            if args.university and r["university"] != args.university:
                continue
            label = r["title"].lower()
            if not args.include_solutions and (r["category"] == "solutions" or "with solutions" in label or "with answers" in label or "and solutions" in label):
                continue
            print(r["title"], r["url"], sep="\t")

if __name__ == "__main__":
    main()
