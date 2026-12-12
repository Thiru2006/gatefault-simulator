# GateFault

**Single stuck-at fault simulation for combinational circuits**

GateFault reads a JSON gate netlist and shows which input vectors expose each fault at a primary output. Use it to investigate fault masking, compare test sets and measure the cost of building a complete detection matrix.

Across eight circuits, exhaustive simulation detected **139 of 142 modeled faults**. On the four-bit ripple-carry adder (RCA4), bit packing produced the same detection matrix as serial simulation with a **49.88x speedup** on the benchmark laptop.

## Quick start

Use Python 3.11 or newer. The simulator and timing benchmarks use only the standard library.

```powershell
git clone https://github.com/Thiru2006/gatefault-simulator.git
cd gatefault-simulator
python -m gatefault --circuit circuits/c17.json --mode exhaustive --engine packed
```

```text
c17 | packed | exhaustive | 32 patterns
Detected 22/22 faults (100.00%) | 234 detection events
Undetected: none
```

A detection event is one vector exposing one fault, even when several outputs change. Coverage counts each detected fault once.

## Why four vectors can outperform eight

In [masking_example.json](circuits/masking_example.json), input order is `A B C`, `N1 = A AND B` and `Y = N1 OR C`. Compare two runs from the repository root.

```powershell
python -m gatefault --circuit circuits/masking_example.json --mode random --patterns 8 --seed 42
python -m gatefault --circuit circuits/masking_example.json --mode custom --vectors 110 010 100 001 --out results/runs/demo
```

| Test set | Events | Distinct faults | Coverage |
|---|---:|---:|---:|
| Eight random draws, seed 42 | 25 | 9/10 | 90% |
| Four selected vectors | 14 | 10/10 | 100% |

The random run misses `A-SA1`. Only `010` exposes it. Setting A to 0 activates the fault, B to 1 lets it pass through the AND gate, and C to 0 prevents the OR gate from masking it.

![The A-SA1 column contains a single detection at vector 010](results/figures/matrix.png)

The [minimum-set test](tests/test_analysis.py) checks all 92 nonempty subsets of fewer than four vectors. None covers all ten faults. This proves minimality for this example.

Use a fresh directory for each `--out` run. GateFault writes `summary.csv`, `matrix.csv` and `undetected.csv`. Import the vector column as text to preserve leading zeros.

## Simulation architecture

```mermaid
flowchart TD
    A[JSON netlist] --> B[Validate drivers and sort gates]
    B --> C[Generate SA0 and SA1 faults]
    C --> D[Serial or packed simulation]
    P[Exhaustive, random or custom vectors] --> D
    D --> E[Compare healthy and faulty outputs]
    E --> F[Detection matrix and CSV reports]
    C --> G[Coverage-only simulation]
    P --> G
    G --> H[First detections and cumulative coverage]
```

Each primary input and gate output contributes two faults. For a circuit with I inputs and G gates, the fault count is `F = 2 * (I + G)`. Forcing a signal affects every fanout branch together.

| Method | How it works | Result |
|---|---|---|
| [Serial](gatefault/analysis.py) | Reuses the healthy trace for each vector and injects one fault at a time | Full matrix |
| [Packed](gatefault/packed.py) | Uses one integer bit per vector, up to 256 vectors per block by default | Full matrix |
| [Fault dropping](gatefault/dropping.py) | Removes a fault after its first detection | First hits and cumulative counts |

The CLI defaults to `--engine serial` and also accepts `--engine packed`. Fault dropping is available through the Python API and benchmark script.

### Supply a circuit

```json
{
  "name": "and_gate",
  "inputs": ["A", "B"],
  "outputs": ["Y"],
  "gates": [
    {"type": "AND", "inputs": ["A", "B"], "output": "Y"}
  ]
}
```

Gate order is arbitrary. The simulator rejects cycles, missing drivers and multiple drivers. `NOT` and `BUF` take one input. `AND`, `OR`, `XOR`, `NAND`, `NOR` and `XNOR` take two or more. XOR computes odd parity.

## Exhaustive results

| Circuit | Vectors | Detected / modeled | Events |
|---|---:|---:|---:|
| AND gate | 4 | 6/6 | 8 |
| C17 | 32 | 22/22 | 234 |
| Full adder | 8 | 16/16 | 60 |
| Half adder | 4 | 8/8 | 16 |
| Masking example | 8 | 10/10 | 22 |
| 2-to-1 multiplexer | 8 | 14/14 | 35 |
| RCA4 | 512 | 58/58 | 13,824 |
| Redundant logic | 4 | 5/8 | 10 |
| **Total** | **580** | **139/142** | **14,209** |

Aggregate fault coverage is **97.89%**. In [redundant logic](circuits/redundant_logic.json), `Y = A OR (A AND B) = A`. Neither stuck value on B can affect Y. Forcing the AND output N to 0 also leaves Y equal to A. All three faults are unobservable for every binary input.

### Runtime and work saved

| RCA4 workload | Serial median | Optimized median | Speedup |
|---|---:|---:|---:|
| [Full matrix with bit packing](results/benchmarks/bit_parallel.csv) | 535.1072 ms | 10.7275 ms | 49.88x |
| [Coverage with fault dropping](results/benchmarks/fault_dropping.csv) | 304.4121 ms | 12.4815 ms | 24.39x |

![Full-matrix runtime for serial and packed simulation on all eight circuits](results/figures/packed_ms.png)

Measured on Windows 11 with Python 3.11.4 and an AMD Ryzen 5 7535HS. Each script alternates execution order over six batches and reports median time per campaign. Timing excludes netlist loading, topological sorting, input generation and CSV export. Each row has its own serial baseline.

Fault dropping reduced checks from **30,808 to 1,544** across the suite (94.99%). RCA4 accounts for 29,696 original checks. On the single AND gate, dropping reduced checks by 25% but ran slightly slower (0.95x).

[Dropping runtime](results/figures/drop_ms.png) | [Checks avoided](results/figures/checks.png) | [Active faults](results/figures/active.png)

### Pattern order

With seeds 0 through 99 and sampling with replacement, 72 of 100 C17 runs and 84 of 100 RCA4 runs reached full coverage within 16 vectors. [Binary enumeration](results/figures/coverage.png) first reached full coverage at vectors 21 and 273 respectively. RCA4 starts with A3 fixed at zero for 256 vectors, delaying activation of A3-SA0.

![Median and 10th to 90th percentile coverage across 100 random seeds compared with binary order](results/figures/random.png)

## Verification and reproduction

Run from the repository root.

```powershell
python -m unittest discover -s tests -v
python -m benchmarks.run_benchmarks
python -m benchmarks.compare_packed
python -m benchmarks.compare_dropping
```

The [benchmark tests](tests/test_benchmarks.py) check healthy outputs against Boolean and arithmetic references and compare all 30,808 detection decisions with a separate evaluator. [Integration tests](tests/test_reproducibility.py) compare both engines' CSV exports across all eight circuits.

The full suite has 43 tests. One plot test skips when the optional dependencies are absent. To regenerate figures in a Python environment of your choice, use the [recorded plotting versions](requirements-plots.txt).

```powershell
python -m pip install -r requirements-plots.txt
python -m benchmarks.plot_results
```

The timing scripts print fresh CSV measurements to standard output. Plotting reads the published timing CSVs, recomputes coverage and writes a new folder under `results/runs/`. The [published figures](results/figures/) stay unchanged.

## Scope and extensions

GateFault models two-state, zero-delay combinational logic with one stuck-at fault at a time. It excludes individual fanout-branch faults, sequential state, unknown values and delay faults. Exhaustive mode accepts 1 to 12 inputs. Both full-matrix engines store one detection byte per vector-fault pair plus Python object overhead.

Useful extensions include branch-specific fault injection, automatic test-set compaction and larger benchmark circuits.
