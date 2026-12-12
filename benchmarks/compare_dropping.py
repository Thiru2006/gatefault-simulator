"""Alternate serial and dropping runs, reporting median ms per campaign."""
import csv
import sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from gatefault.circuit import load_circuit
from gatefault.dropping import coverage_run
from gatefault.patterns import exhaustive
from gatefault.simulator import Simulator

ROOT = Path(__file__).resolve().parents[1] / "circuits"


def compare(path):
    sim = Simulator(load_circuit(path))
    vectors = tuple(exhaustive(len(sim.circuit.inputs)))
    base = coverage_run(sim, vectors, drop=False)
    fast = coverage_run(sim, vectors, drop=True)
    if base.first_hit != fast.first_hit or base.cumulative != fast.cumulative:
        raise ValueError(f"Coverage mismatch in {path.name}")

    batch = max(1, 2000 // base.checks)
    times = {False: [], True: []}
    for i in range(6):
        for drop in ((False, True) if i % 2 == 0 else (True, False)):
            start = perf_counter_ns()
            for _ in range(batch):
                coverage_run(sim, vectors, drop=drop)
            times[drop].append((perf_counter_ns() - start) / batch / 1e6)

    a, b = median(times[False]), median(times[True])
    saved = 100 * (1 - fast.checks / base.checks)
    return [path.stem, base.checks, fast.checks, f"{saved:.2f}",
            f"{a:.4f}", f"{b:.4f}", f"{a/b:.2f}"]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["circuit", "serial", "dropping", "saved_pct",
                     "serial_ms", "drop_ms", "speedup"])
    for path in sorted(ROOT.glob("*.json")):
        writer.writerow(compare(path))
