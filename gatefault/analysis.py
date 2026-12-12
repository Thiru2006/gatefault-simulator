"""Serial fault simulation with a complete detection matrix."""
from dataclasses import dataclass

from .faults import Fault, FaultSimulation, generate_faults
from .simulator import Simulator


@dataclass(frozen=True)
class Campaign:
    faults: tuple[Fault, ...]
    vectors: tuple[tuple[int, ...], ...]
    matrix: tuple[bytes, ...]
    cumulative: tuple[int, ...]
    detected: frozenset[Fault]

    @property
    def undetected(self):
        return tuple(f for f in self.faults if f not in self.detected)

    @property
    def coverage(self):
        return 100 * len(self.detected) / len(self.faults)


def analyze(sim: Simulator, patterns) -> Campaign:
    faults = generate_faults(sim.circuit)
    vectors, rows, counts = [], [], []
    seen = set()

    for bits in patterns:
        vector = tuple(bits)
        trial = FaultSimulation(sim, vector)
        row = bytes(trial.inject(f).detected for f in faults)
        seen.update(f for f, hit in zip(faults, row) if hit)
        vectors.append(vector)
        rows.append(row)
        counts.append(len(seen))

    if not vectors:
        raise ValueError("At least one test vector is required")
    return Campaign(faults, tuple(vectors), tuple(rows), tuple(counts), frozenset(seen))
