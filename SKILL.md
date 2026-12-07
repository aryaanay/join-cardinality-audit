---
name: join-cardinality-audit
description: Diagnose row loss or multiplication in a data join, or predict its size before materializing it.
---

# Audit join cardinality

Identify the full join key, expected relationship, join type, and how the engine treats missing values. Keep the original rows unchanged. If the join uses normalization or casts, check for keys that collapse together after that transformation.

Count rows per key on each side before joining. For matchable key groups with counts L and R, an inner equijoin contributes L times R rows. A left join adds each unmatched left row once. A full join also adds each unmatched right row once. Count nonmatching null-key rows as unmatched on their respective sides. For composite keys, group by the whole tuple. These counts do not describe joins with additional row-level predicates.

Compare actual uniqueness with the intended relationship and report the largest contributors to multiplication. An unchanged total alone is not proof of correctness: dropped rows and duplicate matches can cancel out. Report unmatched input rows separately from multiplied output rows.

For pandas, use `validate="many_to_one"` when joining repeated left-side keys to a unique lookup table. Pandas matches null keys across inputs, unlike ordinary SQL equality. Make missing-key handling explicit before counting or merging. See the [pandas merge reference](https://pandas.pydata.org/pandas-docs/stable/generated/pandas.merge.html).

Do not silently deduplicate. A duplicate may be legitimate, or choosing which row to retain may require business rules. Report expected and observed relationships and counts before proposing a repair. Use synthetic keys in public examples and aggregate counts when reporting private data.

## Worked check

Left keys: A, A, B, C. Right keys: A, A, C, D. The inner join has five rows: four for A and one for C. The left join has six after adding B. The full join has seven after adding D. A many-to-one contract fails because A occurs twice on the right.

## Estimate a CSV join before running it

Run the included Python helper from the skill folder. Repeat the key option for
each column of a composite key. Both CSV files must use the specified headers.

```sh
python scripts/csv_preflight.py left.csv right.csv --key account --key scope --blank-policy sql
```

Choose `sql` to treat a key with any empty field as unmatchable, or `literal`
to match empty strings just like other values. The helper compares exact
strings in UTF-8 CSV files, including whitespace and leading zeros. If the
actual join casts values, normalizes text, uses a different collation, or
applies additional predicates, account for those differences separately.

The report gives inner, left, and full row counts, unmatched input counts, and
the five largest duplicate match groups by default. The groups include key
values, so use `--top 0` if you need to share only aggregate counts. The
helper reads the input files without modifying them and stores counts per
distinct key in memory.
