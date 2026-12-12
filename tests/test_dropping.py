import unittest
from pathlib import Path

from gatefault.analysis import analyze
from gatefault.circuit import load_circuit
from gatefault.dropping import coverage_run
from gatefault.patterns import exhaustive
from gatefault.simulator import Simulator

ROOT = Path(__file__).resolve().parents[1] / "circuits"


class DroppingTests(unittest.TestCase):
    def check_run(self, sim, patterns):
        ref = analyze(sim, patterns)
        first = {}
        for step, row in enumerate(ref.matrix, 1):
            for f, hit in zip(ref.faults, row):
                if hit and f not in first:
                    first[f] = step

        n = len(ref.vectors)
        for drop in (False, True):
            run = coverage_run(sim, ref.vectors, drop=drop)
            self.assertEqual(run.first_hit, first)
            self.assertEqual(run.cumulative, ref.cumulative)
            expected = sum(first.get(f, n) for f in ref.faults) if drop else n * len(ref.faults)
            self.assertEqual(run.checks, expected)

    def test_benchmarks(self):
        for path in sorted(ROOT.glob("*.json")):
            with self.subTest(name=path.stem):
                sim = Simulator(load_circuit(path))
                self.check_run(sim, exhaustive(len(sim.circuit.inputs)))

    def test_repeats_and_partial_coverage(self):
        sim = Simulator(load_circuit(ROOT / "masking_example.json"))
        self.check_run(sim, [(1, 1, 0)] * 3)

    def test_invalid_even_after_full_coverage(self):
        sim = Simulator(load_circuit(ROOT / "and_gate.json"))
        for patterns in ([], [*exhaustive(2), (2, 0)]):
            with self.assertRaises(ValueError):
                coverage_run(sim, patterns, drop=True)
