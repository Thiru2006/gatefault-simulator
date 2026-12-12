import unittest
from itertools import product

from gatefault.gates import evaluate


class GateTests(unittest.TestCase):
    def test_truth_tables(self):
        tables = {
            "AND": "0001", "NAND": "1110",
            "OR": "0111", "NOR": "1000",
            "XOR": "0110", "XNOR": "1001",
            "NOT": "10", "BUF": "01",
        }
        for gate, expected in tables.items():
            width = 1 if len(expected) == 2 else 2
            for index, bits in enumerate(product((0, 1), repeat=width)):
                with self.subTest(gate=gate, inputs=bits):
                    self.assertEqual(evaluate(gate, *bits), int(expected[index]))

    def test_three_inputs(self):
        for gate, expected in zip(("AND", "NAND", "OR", "NOR", "XOR", "XNOR"),
                                  (0, 1, 1, 0, 0, 1)):
            with self.subTest(gate=gate):
                self.assertEqual(evaluate(gate, 1, 0, 1), expected)
        self.assertEqual(evaluate("XOR", 1, 1, 1), 1)

    def test_invalid_inputs(self):
        for bad in (2, -1, "X", None, True, 1.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluate("AND", 0, bad)

    def test_invalid_gate_or_arity(self):
        for args in [("BAD", 1, 0), ("NOT", 0, 1), ("BUF",), ("OR", 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                evaluate(*args)
