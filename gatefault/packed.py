"""Single-fault simulation with multiple patterns per integer."""
from functools import reduce
from itertools import islice
from operator import and_, or_, xor

from .analysis import Campaign
from .faults import generate_faults

OPS = {"AND": and_, "NAND": and_, "OR": or_, "NOR": or_,
       "XOR": xor, "XNOR": xor}
INVERT = {"NAND", "NOR", "XNOR", "NOT"}


def _outputs(sim, inputs, mask, fault=None):
    nets = inputs.copy()
    if fault:
        nets[fault.site] = mask * fault.stuck

    for gate in sim.order:
        if fault and gate.output == fault.site:
            continue

        pins = [nets[name] for name in gate.inputs]

        if gate.type in {"NOT", "BUF"}:
            value = pins[0]
        else:
            value = reduce(OPS[gate.type], pins)

        nets[gate.output] = value ^ mask if gate.type in INVERT else value

    return tuple(nets[name] for name in sim.circuit.outputs)


def analyze_packed(sim, patterns, *, block=256) -> Campaign:
    if type(block) is not int or block < 1:
        raise ValueError("Block size must be a positive integer")

    faults = generate_faults(sim.circuit)

    vectors, rows, counts = [], [], []
    seen = set()
    source = iter(patterns)
    names = sim.circuit.inputs

    while batch := tuple(map(tuple, islice(source, block))):

        for v in batch:
            if len(v) != len(names) or any(type(b) is not int or b not in (0, 1) for b in v):
                raise ValueError(f"Expected {len(names)} binary inputs")

        mask = (1 << len(batch)) - 1

        inputs = {name: sum(v[j] << i for i, v in enumerate(batch))
                  for j, name in enumerate(names)}

        good = _outputs(sim, inputs, mask)

        columns = []

        for f in faults:
            bad = _outputs(sim, inputs, mask, f)

            hits = 0

            for a, b in zip(good, bad):
                hits |= a ^ b

            columns.append(hits)

        for i, vector in enumerate(batch):
            row = bytes((hits >> i) & 1 for hits in columns)

            seen.update(f for f, bit in zip(faults, row) if bit)

            vectors.append(vector)
            rows.append(row)
            counts.append(len(seen))

    if not vectors:
        raise ValueError("At least one test vector is required")

    return Campaign(
        faults, tuple(vectors), tuple(rows),
        tuple(counts), frozenset(seen)
    )
