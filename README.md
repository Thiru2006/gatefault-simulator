# GateFault

A combinational stuck-at fault simulator in development.

Step 1 implements eight zero-delay gates with integer inputs 0 and 1.
NOT and BUF take one input. Other gates take two or more.
Multi-input XOR computes odd parity. Fault injection is planned.

Run from the repository root using Python 3.11 or newer.

    python -m unittest discover -s tests -v
