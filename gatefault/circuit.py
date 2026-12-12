"""Load and validate GateFault JSON netlists."""
import json
from dataclasses import dataclass
from pathlib import Path

from .gates import GATES


@dataclass(frozen=True)
class Gate:
    type: str
    inputs: tuple[str, ...]
    output: str


@dataclass(frozen=True)
class Circuit:
    name: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    gates: tuple[Gate, ...]


def _name(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"Invalid name: {value!r}")
    return value


def _names(values, *, unique=True):
    if not isinstance(values, list) or not values:
        raise ValueError("Expected a nonempty list of signal names")
    names = tuple(_name(v) for v in values)
    if unique and len(set(names)) != len(names):
        raise ValueError("Duplicate port name")
    return names


def parse_circuit(data: dict) -> Circuit:
    if not isinstance(data, dict) or not isinstance(data.get("gates"), list):
        raise ValueError("Expected an object with a gates list")
    name = _name(data.get("name"))
    inputs = _names(data.get("inputs"))
    outputs = _names(data.get("outputs"))
    driven = set(inputs)
    gates = []

    # Register all drivers before checking references.
    for item in data["gates"]:
        if not isinstance(item, dict):
            raise ValueError("Each gate must be an object")
        kind = _name(item.get("type"))
        pins = _names(item.get("inputs"), unique=False)
        out = _name(item.get("output"))
        if kind not in GATES:
            raise ValueError(f"Unknown gate: {kind}")
        if kind in {"BUF", "NOT"}:
            if len(pins) != 1:
                raise ValueError(f"{kind} needs one input")
        elif len(pins) < 2:
            raise ValueError(f"{kind} needs at least two inputs")
        if out in driven:
            raise ValueError(f"Multiple drivers: {out}")
        driven.add(out)
        gates.append(Gate(kind, pins, out))

    required = set(outputs)
    for gate in gates:
        required.update(gate.inputs)
    missing = required - driven
    if missing:
        raise ValueError(f"Undriven signals: {sorted(missing)}")
    return Circuit(name, inputs, outputs, tuple(gates))


def load_circuit(path: str | Path) -> Circuit:
    return parse_circuit(json.loads(Path(path).read_text(encoding="utf-8-sig")))
