import unittest
from pathlib import Path

from gatefault.analysis import analyze
from gatefault.circuit import Circuit, Gate, load_circuit
from gatefault.gates import GATES
from gatefault.packed import analyze_packed
from gatefault.patterns import exhaustive, random_patterns
from gatefault.simulator import Simulator

ROOT = Path(__file__).resolve().parents[1] / "circuits"


class PackedTests(unittest.TestCase):
    def test_all_circuits(self):
        for path in sorted(ROOT.glob("*.json")):
            with self.subTest(name=path.stem):
                sim = Simulator(load_circuit(path))
                vectors = tuple(exhaustive(len(sim.circuit.inputs)))

                self.assertEqual(
                    analyze_packed(sim, vectors),
                    analyze(sim, vectors)
                )

    def test_all_gates(self):
        for kind in sorted(GATES):
            pins = ("A",) if kind in {"NOT", "BUF"} else ("A", "B", "C")

            sim = Simulator(
                Circuit(kind, pins, ("Y",), (Gate(kind, pins, "Y"),))
            )

            vectors = tuple(exhaustive(len(pins)))

            self.assertEqual(
                analyze_packed(sim, vectors, block=3),
                analyze(sim, vectors)
            )

    def test_block_edges(self):
        sim = Simulator(load_circuit(ROOT / "c17.json"))

        vectors = tuple(random_patterns(5, 257, 42))
        ref = analyze(sim, vectors)

        for block in (1, 7, 64, 256, 512):
            self.assertEqual(
                analyze_packed(sim, iter(vectors), block=block),
                ref
            )

    def test_bad_inputs(self):
        sim = Simulator(load_circuit(ROOT / "and_gate.json"))

        for vectors in ([], [(0,)], [(1, 1), (0, 2)], [(True, 1)]):
            with self.assertRaises(ValueError):
                analyze_packed(sim, vectors, block=1)

        with self.assertRaises(ValueError):
            analyze_packed(sim, [(0, 1)], block=0)
