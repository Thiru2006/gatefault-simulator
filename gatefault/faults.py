"""Single stuck-at faults on primary inputs and gate outputs."""
from dataclasses import dataclass

from .circuit import Circuit
from .gates import evaluate
from .simulator import Simulator


@dataclass(frozen=True)
class Fault:
    site: str
    stuck: int

    def __post_init__(self):
        if type(self.stuck) is not int or self.stuck not in (0, 1):
            raise ValueError("Stuck value must be integer 0 or 1")


def generate_faults(circuit: Circuit) -> tuple[Fault, ...]:
    sites = circuit.inputs + tuple(g.output for g in circuit.gates)
    return tuple(Fault(site, bit) for site in sites for bit in (0, 1))


@dataclass
class Result:
    signals: dict[str, int]
    activated: bool
    changed_outputs: tuple[str, ...]

    @property
    def detected(self) -> bool:
        return bool(self.changed_outputs)


class FaultSimulation:
    """Compute one healthy trace and reuse it for independent faults."""

    def __init__(self, sim: Simulator, bits: tuple[int, ...]):
        self.sim = sim
        self.healthy = sim.trace(bits)

    def inject(self, fault: Fault) -> Result:
        if fault.site not in self.healthy:
            raise ValueError(f"Unknown fault site: {fault.site}")

        values = self.healthy.copy()
        if values[fault.site] == fault.stuck:
            return Result(values, False, ())

        values[fault.site] = fault.stuck
        for gate in self.sim.order:
            if gate.output == fault.site:
                continue  # Keep the faulty driver forced.
            pins = (values[name] for name in gate.inputs)
            values[gate.output] = evaluate(gate.type, *pins)

        changed = tuple(name for name in self.sim.circuit.outputs
                        if values[name] != self.healthy[name])
        return Result(values, True, changed)
