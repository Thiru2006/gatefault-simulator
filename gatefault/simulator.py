"""Zero-delay simulation of validated combinational circuits."""
from collections import defaultdict, deque

from .circuit import Circuit, Gate
from .gates import evaluate


def topological_order(circuit: Circuit) -> tuple[Gate, ...]:
    """Order gates using Kahn's algorithm."""
    primary = set(circuit.inputs)
    pending = {}
    consumers = defaultdict(list)
    ready = deque()

    for gate in circuit.gates:
        dependencies = set(gate.inputs) - primary
        pending[gate.output] = len(dependencies)
        if not dependencies:
            ready.append(gate)
        for signal in dependencies:
            consumers[signal].append(gate)

    order = []
    while ready:
        gate = ready.popleft()
        order.append(gate)
        for child in consumers[gate.output]:
            pending[child.output] -= 1
            if pending[child.output] == 0:
                ready.append(child)

    if len(order) != len(circuit.gates):
        blocked = [name for name, count in pending.items() if count]
        raise ValueError(f"Combinational cycle blocks: {blocked}")
    return tuple(order)


class Simulator:
    def __init__(self, circuit: Circuit):
        self.circuit = circuit
        self.order = topological_order(circuit)

    def trace(self, bits: tuple[int, ...]) -> dict[str, int]:
        """Return all signal values for one input vector."""
        if len(bits) != len(self.circuit.inputs):
            raise ValueError(f"Expected {len(self.circuit.inputs)} inputs")
        if any(type(b) is not int or b not in (0, 1) for b in bits):
            raise ValueError("Expected integer 0 or 1")

        values = dict(zip(self.circuit.inputs, bits))
        for gate in self.order:
            pins = (values[name] for name in gate.inputs)
            values[gate.output] = evaluate(gate.type, *pins)
        return values

    def run(self, bits: tuple[int, ...]) -> tuple[int, ...]:
        """Return only primary outputs, in declared order."""
        values = self.trace(bits)
        return tuple(values[name] for name in self.circuit.outputs)
