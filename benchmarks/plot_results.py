"""Generate GateFault benchmark and coverage visualizations."""
import csv
from tempfile import mkdtemp
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

from gatefault.circuit import load_circuit
from gatefault.packed import analyze_packed
from gatefault.patterns import exhaustive, random_patterns
from gatefault.report import label
from gatefault.simulator import Simulator


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results/runs"

INK = "#172d49"
TEAL = "#007969"
BLUE = "#385ac1"
PALE = "#e5edf5"

plt.rcParams.update({
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#bbc9d9",
    "svg.hashsalt": "gatefault",
})


def read(name):
    path = ROOT / "results/benchmarks" / name

    with path.open(encoding="utf-8-sig") as f:
        return {r["circuit"]: r for r in csv.DictReader(f)}


def canvas(title, note, panels=1):
    fig, axes = plt.subplots(
        1, panels, figsize=(11, 5.6), squeeze=False
    )

    fig.subplots_adjust(
        top=.76,
        bottom=.15,
        left=.16 if panels == 1 else .08,
        right=.92,
        wspace=.25
    )

    fig.text(.06, .91, title, size=19, weight="bold")
    fig.text(.06, .84, note, size=11, color="#52667c")

    for ax in axes[0]:
        ax.set_axisbelow(True)
        ax.grid(
            axis="x" if panels == 1 else "y",
            color=PALE
        )

    return fig, axes[0]


def save(out, fig, name):
    for fmt in ("png", "svg"):
        path = out / f"{name}.{fmt}"

        fig.savefig(
            path,
            dpi=240,
            metadata={"Date": None}
        )

        print("Saved", path.name)

    plt.close(fig)


def main():
    drop = read("fault_dropping.csv")
    pack = read("bit_parallel.csv")

    if drop.keys() != pack.keys():
        raise ValueError("Benchmark circuit lists differ")

    names = sorted(
        pack,
        key=lambda n: -int(drop[n]["serial"])
    )

    sims = {}
    runs = {}

    # Recompute exhaustive campaigns and validate saved counts.
    for n in names:
        circuit = load_circuit(ROOT / f"circuits/{n}.json")

        sim = sims[n] = Simulator(circuit)

        r = runs[n] = analyze_packed(
            sim,
            exhaustive(len(circuit.inputs))
        )

        p = len(r.vectors)
        f = len(r.faults)

        checks = p * f - sum(r.cumulative[:-1])

        actual = (p, f, p * f, checks)

        recorded = (
            int(pack[n]["patterns"]),
            int(pack[n]["faults"]),
            int(drop[n]["serial"]),
            int(drop[n]["dropping"])
        )

        if actual != recorded:
            raise ValueError(f"Benchmark mismatch for {n}")

        print("Validated", n)

    RUNS.mkdir(parents=True, exist_ok=True)
    out = Path(mkdtemp(prefix="figures-", dir=str(RUNS)))
    print("Figures:", out)

    y = np.arange(len(names))

    # Figures 1 and 2: runtime comparisons.
    comparisons = [
        (
            drop,
            "drop_ms",
            "Fault dropping",
            "First detections and cumulative coverage"
        ),
        (
            pack,
            "packed_ms",
            "Bit packing",
            "Full detection matrix and cumulative coverage"
        ),
    ]

    for data, key, method, task in comparisons:
        fig, (ax,) = canvas(
            method + " vs serial simulation",
            task + "  /  Median of six batches  /  Speedup at right"
        )

        a = [float(data[n]["serial_ms"]) for n in names]
        b = [float(data[n][key]) for n in names]

        ax.hlines(y, a, b, color="#98aec4", lw=2)

        ax.scatter(
            a, y, color=BLUE,
            s=65, zorder=3, label="Serial"
        )

        ax.scatter(
            b, y, color=TEAL,
            marker="D", s=40,
            zorder=3, label=method
        )

        ax.set(
            xscale="log",
            xlabel="Milliseconds per campaign (log scale)"
        )

        ax.set_yticks(y, names)
        ax.invert_yaxis()
        ax.legend(loc="lower right", frameon=False)

        for i, n in enumerate(names):
            ax.text(
                1.01, i,
                data[n]["speedup"] + "x",
                transform=ax.get_yaxis_transform(),
                va="center",
                weight="bold"
            )

        save(out, fig, key)

    # Figure 3: eliminated fault checks.
    fig, (ax,) = canvas(
        "Fault checks avoided",
        "Fault dropping  /  Exhaustive binary order"
    )

    saved = [float(drop[n]["saved_pct"]) for n in names]

    bars = ax.barh(y, saved, color=TEAL, height=.60)

    ax.bar_label(bars, fmt="%.2f%%", padding=5)
    ax.set_yticks(y, names)
    ax.invert_yaxis()

    ax.set(
        xlim=(0, 105),
        xlabel="Reduction in fault checks (%)"
    )

    save(out, fig, "checks")

    # Figure 4: detection matrix.
    r = runs["masking_example"]

    fig, (ax,) = canvas(
        "Which patterns detect each fault?",
        "Y = (A AND B) OR C  /  A filled cell marks a detection"
    )

    ax.grid(False)

    ax.imshow(
        [list(row) for row in r.matrix],
        cmap=ListedColormap([PALE, TEAL]),
        aspect="auto",
        interpolation="nearest",
        vmin=0,
        vmax=1
    )

    ax.set_xticks(
        range(len(r.faults)),
        list(map(label, r.faults))
    )

    ax.set_yticks(
        range(len(r.vectors)),
        ["".join(map(str, v)) for v in r.vectors]
    )

    ax.set_ylabel("Input vector (ABC)")

    for i, row in enumerate(r.matrix):
        for j, hit in enumerate(row):
            if hit:
                ax.text(
                    j, i, "1",
                    ha="center",
                    va="center",
                    color="white"
                )

    save(out, fig, "matrix")

    # Figures 5, 6 and 7: pattern-dependent behavior.
    experiments = [
        (
            "coverage",
            "Cumulative fault coverage",
            "Exhaustive binary order  /  After each vector"
        ),
        (
            "active",
            "Faults still under test",
            "Active before each vector  /  Sum of counts equals checks"
        ),
        (
            "random",
            "Random sampling vs exhaustive binary order",
            "Blue = binary order  /  Green = median and 10th-90th percentiles  /  100 seeds"
        ),
    ]

    for mode, title, note in experiments:
        fig, axes = canvas(title, note, 2)

        for ax, n in zip(axes, ("c17", "rca4")):
            r = runs[n]

            p = len(r.vectors)
            f = len(r.faults)

            x = np.arange(1, p + 1)
            counts = np.array(r.cumulative)

            ax.set(
                xscale="log",
                xlim=(1, p),
                xlabel="Vectors applied (log scale)"
            )

            ticks = [2**i for i in range(p.bit_length())]

            ax.set_xticks(ticks, ticks)
            ax.minorticks_off()

            if mode == "active":
                active = f - np.r_[0, counts[:-1]]

                ax.step(
                    x, active,
                    where="post",
                    color=TEAL,
                    lw=2
                )

                ax.set(
                    ylabel="Active faults",
                    xlabel="Vector index (log scale)",
                    title=f"{n.upper()}   /   {active.sum():,} checks"
                )

            else:
                ax.step(
                    x,
                    100 * counts / f,
                    where="post",
                    color=BLUE,
                    lw=2
                )

                first_full = r.cumulative.index(f) + 1

                ax.set(
                    ylim=(0, 105),
                    ylabel="Coverage (%)",
                    title=f"{n.upper()}   /   Binary order reaches 100% at {first_full}"
                )

            if mode == "random":
                width = len(r.vectors[0])

                trials = [
                    analyze_packed(
                        sims[n],
                        random_patterns(width, p, seed)
                    ).cumulative
                    for seed in range(100)
                ]

                a = np.array(trials)

                low, mid, high = np.percentile(
                    100 * a / f,
                    [10, 50, 90],
                    axis=0
                )

                ax.fill_between(
                    x, low, high,
                    step="post",
                    color=TEAL,
                    alpha=.17
                )

                ax.step(
                    x, mid,
                    where="post",
                    color=TEAL,
                    linestyle="--",
                    lw=2
                )

                print(
                    n,
                    "full coverage by 16 vectors:",
                    int(sum(a[:, 15] == f)),
                    "/ 100"
                )

        save(out, fig, mode)


if __name__ == "__main__":
    main()
