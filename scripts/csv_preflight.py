"""Estimate CSV equijoin sizes without materializing joined rows."""

import argparse
from collections import Counter
import csv
import heapq
import json


def count_keys(filename, columns, blank_policy):
    counts = Counter()
    unmatchable = 0
    with open(filename, encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        header = next(reader, [])
        if len(set(header)) != len(header) or any(column not in header for column in columns):
            raise ValueError(f"{filename}: missing join columns or duplicate headers")
        positions = [header.index(column) for column in columns]
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"{filename}:{reader.line_num}: row width differs from header")
            key = tuple(row[position] for position in positions)
            if blank_policy == "sql" and "" in key:
                unmatchable += 1
            else:
                counts[key] += 1
    return counts, unmatchable


def estimate(left, right, left_nulls, right_nulls, top):
    inner = sum(count * right[key] for key, count in left.items())
    unmatched_left = left_nulls + sum(count for key, count in left.items() if key not in right)
    unmatched_right = right_nulls + sum(count for key, count in right.items() if key not in left)
    products = (
        (key, count, right[key]) for key, count in left.items()
        if key in right and (count > 1 or right[key] > 1)
    )
    contributors = heapq.nsmallest(top, products, key=lambda row: (-row[1] * row[2], row[0]))
    return {
        "inner": inner,
        "left": inner + unmatched_left,
        "full": inner + unmatched_left + unmatched_right,
        "unmatched_left": unmatched_left,
        "unmatched_right": unmatched_right,
        "largest_duplicate_matches": [
            {"key": key, "left": l_count, "right": r_count, "rows": l_count * r_count}
            for key, l_count, r_count in contributors
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--key", action="append", required=True, help="Repeat for a composite key")
    parser.add_argument("--blank-policy", choices=("sql", "literal"), required=True)
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args()
    if args.top < 0 or len(set(args.key)) != len(args.key):
        parser.error("Use distinct keys and a nonnegative --top.")
    try:
        left, left_nulls = count_keys(args.left, args.key, args.blank_policy)
        right, right_nulls = count_keys(args.right, args.key, args.blank_policy)
        report = estimate(left, right, left_nulls, right_nulls, args.top)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"CSV preflight failed: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
