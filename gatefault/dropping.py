"""Coverage-only simulation, optionally dropping detected faults."""
from dataclasses import dataclass

from .faults import Fault, FaultSimulation, generate_faults
from .simulator import Simulator


@dataclass
class CoverageRun:
    first_hit: dict[Fault, int]
    cumulative: tuple[int, ...]
    checks: int


def coverage_run(sim: Simulator, patterns, *, drop: bool) -> CoverageRun:
    active = generate_faults(sim.circuit)
    first = {}
    counts = []
    checks = 0

    for step, bits in enumerate(patterns, 1):
        trial = FaultSimulation(sim, tuple(bits))
        checks += len(active)
        for fault in active:
            if trial.inject(fault).detected:
                first.setdefault(fault, step)
        if drop:
            active = tuple(f for f in active if f not in first)
        counts.append(len(first))

    if not counts:
        raise ValueError("At least one test vector is required")
    return CoverageRun(first, tuple(counts), checks)
