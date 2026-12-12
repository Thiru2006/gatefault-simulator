"""Exhaustive functional and fault-matrix checks for the benchmark netlists."""
import unittest
from graphlib import TopologicalSorter
from itertools import product
from pathlib import Path

from gatefault.analysis import analyze
from gatefault.circuit import load_circuit
from gatefault.simulator import Simulator

ROOT = Path(__file__).resolve().parents[1] / "circuits"


def number(bits):
    return int("".join(map(str, bits)), 2)


def c17(a, b, c, d, e):
    enable = 1 - (c & d)
    return ((a & c) | (b & enable), (b | e) & enable)


# Expected outputs as unsigned integers, most significant bit first.
CASES = {
    "and_gate": lambda a, b: a & b,
    "half_adder": lambda a, b: a + b,
    "full_adder": lambda a, b, c: a + b + c,
    "mux2": lambda a, b, s: b if s else a,
    "rca4": lambda *v: number(v[:4]) + number(v[4:8]) + v[8],
    "redundant_logic": lambda a, b: a,
    "c17": lambda *v: number(c17(*v)),
    "masking_example": lambda a, b, c: (a & b) | c,
}


def packed_outputs(circuit, vectors, fault=None):
    """Bit i represents vector i."""
    mask = (1 << len(vectors)) - 1
    nets = {}

    for j, name in enumerate(circuit.inputs):
        nets[name] = sum(v[j] << i for i, v in enumerate(vectors))

    if fault and fault.site in nets:
        nets[fault.site] = mask * fault.stuck

    drivers = {g.output: g for g in circuit.gates}
    graph = TopologicalSorter({out: g.inputs for out, g in drivers.items()})

    for signal in graph.static_order():
        if signal in nets:
            continue

        gate = drivers[signal]
        pins = [nets[name] for name in gate.inputs]

        if fault and gate.output == fault.site:
            value = mask * fault.stuck
        elif gate.type == "NOT":
            value = mask ^ pins[0]
        else:
            a, b = pins
            value = {"AND": a & b, "OR": a | b, "XOR": a ^ b,
                     "NAND": mask ^ (a & b)}[gate.type]

        nets[gate.output] = value

    return tuple(nets[name] for name in circuit.outputs)


class BenchmarkTests(unittest.TestCase):
    def test_functions(self):
        for name, reference in CASES.items():
            sim = Simulator(load_circuit(ROOT / f"{name}.json"))

            for v in product((0, 1), repeat=len(sim.circuit.inputs)):
                with self.subTest(circuit=name, vector=v):
                    self.assertEqual(number(sim.run(v)), reference(*v))

    def test_fault_matrices(self):
        for name in CASES:
            circuit = load_circuit(ROOT / f"{name}.json")
            vectors = list(product((0, 1), repeat=len(circuit.inputs)))

            result = analyze(Simulator(circuit), vectors)
            good = packed_outputs(circuit, vectors)

            sites = set(circuit.inputs) | {g.output for g in circuit.gates}

            self.assertEqual(len(result.faults), 2 * len(sites))

            for j, fault in enumerate(result.faults):
                bad = packed_outputs(circuit, vectors, fault)

                expected = 0

                for a, b in zip(good, bad):
                    expected |= a ^ b

                actual = sum(
                    row[j] << i for i, row in enumerate(result.matrix)
                )

                self.assertEqual(actual, expected, (name, fault))

            missed = {(f.site, f.stuck) for f in result.undetected}

            expected_misses = {("B", 0), ("B", 1), ("N", 0)}

            self.assertEqual(
                missed,
                expected_misses if name == "redundant_logic" else set()
            )
