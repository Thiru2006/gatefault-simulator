import csv
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "gatefault", "--circuit",
             "circuits/masking_example.json", *args],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )

    def test_exhaustive(self):
        p = self.invoke("--mode", "exhaustive")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("10/10 faults (100.00%) | 22 detection events", p.stdout)

    def test_custom(self):
        p = self.invoke("--mode", "custom", "--vectors", "110", "010", "100", "001")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("4 patterns", p.stdout)
        self.assertIn("100.00%", p.stdout)

    def test_csv_and_no_overwrite(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / "trial"
            args = ("--mode", "random", "--patterns", "8", "--seed", "42",
                    "--out", str(out))
            p = self.invoke(*args)
            self.assertEqual(p.returncode, 0, p.stderr)
            with (out / "summary.csv").open(newline="", encoding="utf-8") as f:
                self.assertEqual(next(csv.DictReader(f))["coverage_pct"], "90.00")
            with (out / "matrix.csv").open(newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[2]["vector"], "001")
            self.assertEqual(sum(int(r["new"]) for r in rows), 9)
            self.assertTrue(all(r["A-SA1"] == "0" for r in rows))
            with (out / "undetected.csv").open(newline="", encoding="utf-8") as f:
                self.assertEqual(list(csv.DictReader(f)), [{"site": "A", "stuck": "1"}])
            self.assertEqual(self.invoke(*args).returncode, 2)

    def test_bad_options(self):
        for args in [("random",), ("custom", "--vectors", "0X1"),
                     ("exhaustive", "--seed", "42")]:
            p = self.invoke("--mode", *args)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn("Traceback", p.stderr)
