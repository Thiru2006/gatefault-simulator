import unittest
from itertools import product
from pathlib import Path

from gatefault.circuit import Circuit, Gate, load_circuit
from gatefault.simulator import Simulator

EXAMPLE = Path(__file__).resolve().parents[1] / "circuits" / "masking_example.json"


class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.sim = Simulator(load_circuit(EXAMPLE))

    def test_order(self):
        self.assertEqual([g.output for g in self.sim.order], ["N1", "Y"])

    def test_truth_table(self):
        for bits, expected in zip(product((0, 1), repeat=3), "01010111"):
            with self.subTest(bits=bits):
                self.assertEqual(self.sim.run(bits), (int(expected),))

    def test_independent_traces(self):
        first = self.sim.trace((1, 1, 0))
        second = self.sim.trace((0, 0, 1))
        self.assertEqual((first["N1"], second["N1"]), (1, 0))
        self.assertEqual((first["Y"], second["Y"]), (1, 1))

    def test_half_adder(self):
        circuit = Circuit("half", ("A", "B"), ("CARRY", "SUM"), (
            Gate("XOR", ("A", "B"), "SUM"),
            Gate("AND", ("A", "B"), "CARRY"),
        ))
        sim = Simulator(circuit)
        for a, b in product((0, 1), repeat=2):
            self.assertEqual(sim.run((a, b)), divmod(a + b, 2))

    def test_tied_internal_pins(self):
        circuit = Circuit("tied", ("A",), ("Y",), (
            Gate("NAND", ("N", "N"), "Y"),
            Gate("BUF", ("A",), "N"),
        ))
        sim = Simulator(circuit)
        self.assertEqual(sim.run((1,)), (0,))
        self.assertEqual(sim.run((0,)), (1,))

    def test_cycle(self):
        circuit = Circuit("loop", ("A",), ("Y",), (
            Gate("AND", ("A", "Y"), "N"),
            Gate("NOT", ("N",), "Y"),
        ))
        with self.assertRaisesRegex(ValueError, "cycle"):
            Simulator(circuit)

    def test_invalid_vectors(self):
        for bits in [(0, 1), (1, 0, 0, 1), (1, 2, 0), (True, 0, 1)]:
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                self.sim.run(bits)
