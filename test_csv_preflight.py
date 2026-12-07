import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "csv_preflight.py"


class PreflightTests(unittest.TestCase):
    def test_counts_against_materialized_composite_joins(self):
        left = [("A", "1"), ("A", "1"), ("A", "2"), ("", "1")]
        right = [("A", "1"), ("A", "1"), ("B", "1"), ("", "1")]
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / name for name in ("left.csv", "right.csv")]
            for path, rows in zip(paths, (left, right)):
                with path.open("w", newline="", encoding="utf-8-sig") as file:
                    writer = csv.writer(file)
                    writer.writerow(("account", "scope"))
                    writer.writerows(rows)
            for policy, expected in [("sql", (4, 6, 8)), ("literal", (5, 6, 7))]:
                with self.subTest(policy=policy):
                    pairs = [
                        (i, j) for i, l_key in enumerate(left) for j, r_key in enumerate(right)
                        if l_key == r_key and (policy == "literal" or "" not in l_key)
                    ]
                    left_only = [(i, None) for i in range(len(left)) if i not in {l for l, _ in pairs}]
                    right_only = [(None, j) for j in range(len(right)) if j not in {r for _, r in pairs}]
                    report = json.loads(subprocess.check_output([
                        sys.executable, SCRIPT, *paths, "--key", "account", "--key", "scope",
                        "--blank-policy", policy,
                    ], text=True))
                    actual = tuple(report[key] for key in ("inner", "left", "full"))
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual, tuple(map(len, (pairs, pairs + left_only, pairs + left_only + right_only))))
                    self.assertEqual(report["unmatched_left"], len(left_only))
                    self.assertEqual(report["unmatched_right"], len(right_only))
                    self.assertEqual(report["largest_duplicate_matches"][0]["rows"], 4)

    def test_rejects_malformed_row(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "bad.csv"
            file.write_text("id,name\n1\n", encoding="utf-8")
            result = subprocess.run([
                sys.executable, SCRIPT, file, file, "--key", "id", "--blank-policy", "sql",
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("row width", result.stderr)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
