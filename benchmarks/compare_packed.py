"""Compare full campaigns, including packing and matrix construction."""
import csv
import sys
from pathlib import Path
from statistics import median
from timeit import Timer

from gatefault.analysis import analyze
from gatefault.circuit import load_circuit
from gatefault.packed import analyze_packed
from gatefault.patterns import exhaustive
from gatefault.simulator import Simulator

ROOT = Path(__file__).resolve().parents[1] / "circuits"


def compare(path):
    sim = Simulator(load_circuit(path))
    vectors = tuple(exhaustive(len(sim.circuit.inputs)))

    ref = analyze(sim, vectors)

    if analyze_packed(sim, vectors) != ref:
        raise ValueError(f"Campaign mismatch in {path.name}")

    timers = [
        Timer(lambda: analyze(sim, vectors)),
        Timer(lambda: analyze_packed(sim, vectors))
    ]

    batches = [
        max(1, int(0.02 / max(t.timeit(1), 1e-6)))
        for t in timers
    ]

    samples = [[], []]

    for i in range(6):
        for j in ((0, 1) if i % 2 == 0 else (1, 0)):
            n = batches[j]
            samples[j].append(
                1000 * timers[j].timeit(n) / n
            )

    a, b = map(median, samples)

    return [
        path.stem,
        len(vectors),
        len(ref.faults),
        f"{a:.4f}",
        f"{b:.4f}",
        f"{a/b:.2f}"
    ]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")

    writer.writerow([
        "circuit",
        "patterns",
        "faults",
        "serial_ms",
        "packed_ms",
        "speedup"
    ])

    for path in sorted(ROOT.glob("*.json")):
        writer.writerow(compare(path))
