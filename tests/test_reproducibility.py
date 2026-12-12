"""End-to-end checks for reports and repeatable figure generation."""

import csv
import subprocess
import sys
import unittest

from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


class ReproTests(unittest.TestCase):

    def test_cli_exports(self):
        circuits = sorted((ROOT / "circuits").glob("*.json"))

        self.assertTrue(circuits)

        for circuit in circuits:
            with self.subTest(circuit=circuit.stem), TemporaryDirectory() as tmp:

                reports = []

                for engine in ("serial", "packed"):
                    out = Path(tmp) / engine

                    cmd = [
                        sys.executable,
                        "-m", "gatefault",
                        "--circuit", str(circuit),
                        "--engine", engine,
                        "--mode", "exhaustive",
                        "--out", str(out)
                    ]

                    p = subprocess.run(
                        cmd,
                        cwd=ROOT,
                        capture_output=True,
                        timeout=30
                    )

                    self.assertEqual(p.returncode, 0, p.stderr)

                    with (out / "summary.csv").open(
                        newline="", encoding="utf-8"
                    ) as f:
                        summary, = csv.DictReader(f)

                    self.assertEqual(
                        summary.pop("engine"),
                        engine
                    )

                    reports.append((
                        summary,
                        (out / "matrix.csv").read_bytes(),
                        (out / "undetected.csv").read_bytes()
                    ))

                self.assertEqual(reports[0], reports[1])

    @unittest.skipUnless(
        find_spec("matplotlib") and find_spec("numpy"),
        "Optional plots"
    )
    def test_plot_rerun(self):
        from benchmarks import plot_results as plots

        names = {
            "active",
            "checks",
            "coverage",
            "drop_ms",
            "matrix",
            "packed_ms",
            "random"
        }

        expected = {
            f"{n}.{ext}"
            for n in names
            for ext in ("png", "svg")
        }

        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            runs = Path(tmp) / "runs"

            with patch.object(plots, "RUNS", runs):
                plots.main()
                plots.main()

            folders = list(runs.glob("figures-*"))

            self.assertEqual(len(folders), 2)

            for folder in folders:
                self.assertEqual(
                    {
                        p.name
                        for p in folder.iterdir()
                        if p.stat().st_size
                    },
                    expected
                )
