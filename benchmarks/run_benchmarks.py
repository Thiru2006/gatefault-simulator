"""Run exhaustive fault simulation across the benchmark circuits."""

from pathlib import Path

from gatefault.analysis import analyze
from gatefault.circuit import load_circuit
from gatefault.patterns import exhaustive
from gatefault.report import label
from gatefault.simulator import Simulator


ROOT = Path(__file__).resolve().parents[1]


def main():
    totals = [0] * 5

    print("=" * 94)
    print("                     GATEFAULT BENCHMARK REPORT")
    print("=" * 94)

    print(
        f"{'Circuit':<20}"
        f"{'Patterns':>10}"
        f"{'Faults':>10}"
        f"{'Detected':>11}"
        f"{'Pairs':>12}"
        f"{'Events':>12}"
        f"{'Coverage':>14}"
    )

    print("-" * 94)

    for path in sorted((ROOT / "circuits").glob("*.json")):
        circuit = load_circuit(path)

        result = analyze(
            Simulator(circuit),
            exhaustive(len(circuit.inputs))
        )

        patterns = len(result.vectors)
        faults = len(result.faults)
        detected = len(result.detected)
        pairs = patterns * faults
        events = sum(map(sum, result.matrix))

        stats = [patterns, faults, detected, pairs, events]

        totals = [a + b for a, b in zip(totals, stats)]

        print(
            f"{circuit.name:<20}"
            f"{patterns:>10}"
            f"{faults:>10}"
            f"{detected:>11}"
            f"{pairs:>12}"
            f"{events:>12}"
            f"{result.coverage:>13.2f}%"
        )

        if result.undetected:
            missing = ", ".join(map(label, result.undetected))
            print(f"  Undetected: {missing}")

    print("-" * 94)

    patterns, faults, detected, pairs, events = totals

    if faults == 0:
        raise ValueError("No benchmark faults found")

    coverage = 100 * detected / faults

    print(
        f"{'TOTAL':<20}"
        f"{patterns:>10}"
        f"{faults:>10}"
        f"{detected:>11}"
        f"{pairs:>12}"
        f"{events:>12}"
        f"{coverage:>13.2f}%"
    )

    print("=" * 94)


if __name__ == "__main__":
    main()
