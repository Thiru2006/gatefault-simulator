"""Pattern sources in declared primary-input order."""
from itertools import product
from random import Random


def exhaustive(width: int):
    if not 1 <= width <= 12:
        raise ValueError("Exhaustive mode supports 1 to 12 inputs")
    return product((0, 1), repeat=width)


def random_patterns(width: int, count: int, seed: int):
    if width < 1 or count < 1:
        raise ValueError("Width and count must be positive")
    rng = Random(seed)
    for _ in range(count):
        yield tuple(rng.getrandbits(1) for _ in range(width))


def custom(width: int, vectors):
    for text in vectors:
        if (not isinstance(text, str) or width < 1 or len(text) != width
                or set(text) - {"0", "1"}):
            raise ValueError(f"Expected {width} binary digits, got {text!r}")
        yield tuple(map(int, text))
