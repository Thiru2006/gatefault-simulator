"""Two-state, zero-delay logic gates."""

GATES = {"AND", "OR", "XOR", "NAND", "NOR", "XNOR", "NOT", "BUF"}


def evaluate(gate: str, *bits: int) -> int:
    """Evaluate a gate using integer logic levels only."""
    if gate not in GATES:
        raise ValueError(f"Unknown gate: {gate}")
    if gate in {"NOT", "BUF"}:
        if len(bits) != 1:
            raise ValueError(f"{gate} requires exactly one input")
    elif len(bits) < 2:
        raise ValueError(f"{gate} requires at least two inputs")
    if any(type(b) is not int or b not in (0, 1) for b in bits):
        raise ValueError("Expected integer 0 or 1")

    if gate in {"AND", "NAND"}:
        result = min(bits)
    elif gate in {"OR", "NOR"}:
        result = max(bits)
    elif gate in {"XOR", "XNOR"}:
        result = sum(bits) % 2
    else:
        result = bits[0]

    return 1 - result if gate in {"NAND", "NOR", "XNOR", "NOT"} else result
