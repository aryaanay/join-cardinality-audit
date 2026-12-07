![Join Cardinality Audit logo: two key groups converging into a single join result](logo.svg)

# Join Cardinality Audit

See how many rows a CSV join will produce before running it. The audit counts
duplicate key groups and unmatched rows, so you can trace where data will
multiply or drop out before committing to the full join.

## Run a preflight

With Python 3, run the dependency-free helper from this repository:

```sh
python scripts/csv_preflight.py left.csv right.csv --key account --key scope --blank-policy sql
```

Repeat `--key` for each column in a composite key. The report gives exact
inner, left, and full equijoin row counts for the selected policy, plus the
largest duplicate match groups. Use `--top 0` for aggregate counts only.

For example, a key that occurs twice in each file contributes four matched rows.
A left join also keeps unmatched left rows, and a full join keeps unmatched rows
from both files.

Read [SKILL.md](SKILL.md) for the full agent workflow, including how to check the
expected relationship and interpret duplicate groups.

## Scope

The helper compares exact CSV strings. Choose `sql` to leave keys containing
an empty field unmatched, or `literal` to let empty strings match. Database
casts, collations, and additional predicates can produce different results.
Memory scales with the number of distinct keys. The helper reads local CSV files
without modifying them.

Run `python test_csv_preflight.py` to reproduce the synthetic checks.
