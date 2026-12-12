import unittest
from itertools import combinations
from pathlib import Path

from gatefault.analysis import analyze
from gatefault.circuit import load_circuit
from gatefault.faults import Fault
from gatefault.patterns import custom, exhaustive, random_patterns
from gatefault.simulator import Simulator

EXAMPLE = Path(__file__).resolve().parents[1] / "circuits" / "masking_example.json"


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.sim = Simulator(load_circuit(EXAMPLE))

    def test_matrix(self):
        r = analyze(self.sim, exhaustive(3))
        self.assertEqual(r.cumulative, (3, 5, 6, 6, 7, 7, 10, 10))
        self.assertEqual(sum(map(sum, r.matrix)), 22)
        self.assertEqual(r.coverage, 100)
        self.assertEqual(r.undetected, ())
        col = r.faults.index(Fault("N1", 0))
        self.assertEqual([i for i, row in enumerate(r.matrix) if row[col]], [6])

    def test_repeated_vector(self):
        r = analyze(self.sim, custom(3, ["110", "110"]))
        self.assertEqual(r.cumulative, (4, 4))
        self.assertEqual(r.coverage, 40)
        self.assertEqual(len(r.undetected), 6)
        self.assertEqual(r.detected, {Fault(s, 0) for s in ("A", "B", "Y", "N1")})

    def test_minimum_set(self):
        r = analyze(self.sim, exhaustive(3))
        for size in (1, 2, 3):
            for rows in combinations(r.matrix, size):
                self.assertFalse(all(map(any, zip(*rows))))
        short = analyze(self.sim, custom(3, ["110", "010", "100", "001"]))
        self.assertEqual(short.coverage, 100)

    def test_seed(self):
        first = analyze(self.sim, random_patterns(3, 8, 42))
        self.assertEqual(len(first.vectors), 8)
        self.assertEqual(first, analyze(self.sim, random_patterns(3, 8, 42)))

    def test_invalid_patterns(self):
        with self.assertRaises(ValueError):
            exhaustive(13)
        for source in (custom(3, []), custom(3, ["01"]), custom(3, ["0X1"]),
                       random_patterns(3, 0, 42)):
            with self.assertRaises(ValueError):
                analyze(self.sim, source)
