import json
import unittest
from pathlib import Path

from gatefault.circuit import load_circuit, parse_circuit

EXAMPLE = Path(__file__).resolve().parents[1] / "circuits" / "masking_example.json"


class CircuitTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXAMPLE.read_text(encoding="utf-8-sig"))

    def test_forward_reference(self):
        circuit = load_circuit(EXAMPLE)
        self.assertEqual(circuit.inputs, ("A", "B", "C"))
        self.assertEqual(circuit.outputs, ("Y",))
        self.assertEqual(circuit.gates[0].inputs[0], circuit.gates[1].output)

    def test_tied_pins(self):
        self.data["gates"][1]["inputs"] = ["A", "A"]
        self.assertEqual(parse_circuit(self.data).gates[1].inputs, ("A", "A"))

    def test_multiple_drivers(self):
        for signal in ("A", "Y"):
            self.data["gates"][1]["output"] = signal
            with self.assertRaisesRegex(ValueError, "Multiple drivers"):
                parse_circuit(self.data)

    def test_undriven_output(self):
        self.data["outputs"] = ["Z"]
        with self.assertRaisesRegex(ValueError, "Undriven"):
            parse_circuit(self.data)

    def test_invalid_gate(self):
        for change in ({"type": "BAD"}, {"type": "NOT"}, {"inputs": ["A"]},
                       {"inputs": ["A", "Z"]}, {"output": ""}):
            data = self.data.copy()
            data["gates"] = [self.data["gates"][0], self.data["gates"][1] | change]
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_circuit(data)

    def test_invalid_ports(self):
        for ports in ([], ["A", "B", "C", "A"], "ABC", [1]):
            self.data["inputs"] = ports
            with self.assertRaises(ValueError):
                parse_circuit(self.data)
