import unittest
from itertools import product
from pathlib import Path

from gatefault.circuit import Circuit, Gate, load_circuit
from gatefault.faults import Fault, FaultSimulation, generate_faults
from gatefault.simulator import Simulator

EXAMPLE = Path(__file__).resolve().parents[1] / "circuits" / "masking_example.json"


class FaultTests(unittest.TestCase):
    def setUp(self):
        self.sim = Simulator(load_circuit(EXAMPLE))

    def test_population(self):
        faults = generate_faults(self.sim.circuit)
        self.assertEqual(len(faults), 10)
        self.assertEqual(set(faults), {
            Fault(s, v) for s in ("A", "B", "C", "N1", "Y") for v in (0, 1)
        })

    def test_all_80_pairs(self):
        for bits in product((0, 1), repeat=3):
            trial = FaultSimulation(self.sim, bits)
            a, b, c = bits
            good = (a & b) | c
            for f in generate_faults(self.sim.circuit):
                with self.subTest(bits=bits, fault=f):
                    k = f.stuck
                    expected = {
                        "A": (k & b) | c,
                        "B": (a & k) | c,
                        "C": (a & b) | k,
                        "N1": k | c,
                        "Y": k,
                    }[f.site]
                    r = trial.inject(f)
                    self.assertEqual(r.signals[f.site], k)
                    self.assertEqual(r.signals["Y"], expected)
                    self.assertEqual(r.detected, expected != good)

    def test_masking(self):
        trial = FaultSimulation(self.sim, (1, 1, 1))
        r = trial.inject(Fault("N1", 0))
        self.assertTrue(r.activated)
        self.assertFalse(r.detected)

    def test_no_leakage(self):
        trial = FaultSimulation(self.sim, (1, 1, 0))
        self.assertTrue(trial.inject(Fault("N1", 0)).detected)
        self.assertFalse(trial.inject(Fault("N1", 1)).activated)
        self.assertEqual(trial.healthy["N1"], 1)

    def test_fanout(self):
        circuit = Circuit("fanout", ("A",), ("Y", "Z"), (
            Gate("BUF", ("A",), "Y"), Gate("NOT", ("A",), "Z"),
        ))
        trial = FaultSimulation(Simulator(circuit), (0,))
        self.assertEqual(trial.inject(Fault("A", 1)).changed_outputs, ("Y", "Z"))
        self.assertEqual(trial.inject(Fault("Y", 1)).changed_outputs, ("Y",))

    def test_invalid_faults(self):
        trial = FaultSimulation(self.sim, (0, 0, 0))
        with self.assertRaises(ValueError):
            trial.inject(Fault("missing", 0))
        for bad in (2, -1, True, 1.0, "X"):
            with self.assertRaises(ValueError):
                Fault("N1", bad)
