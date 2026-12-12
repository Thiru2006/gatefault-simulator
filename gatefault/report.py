"""Export a completed campaign without rerunning the simulator."""
import csv
from pathlib import Path

from .analysis import Campaign


def label(fault):
    return f"{fault.site}-SA{fault.stuck}"


def export(folder: Path, summary: dict, result: Campaign):
    folder.mkdir(parents=True, exist_ok=False)
    with (folder / "summary.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary))
        writer.writeheader()
        writer.writerow(summary)

    with (folder / "matrix.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["step", "vector", "new", "cumulative", "coverage_pct",
                         *map(label, result.faults)])
        previous = 0
        rows = zip(result.vectors, result.matrix, result.cumulative, strict=True)
        for i, (bits, row, count) in enumerate(rows, 1):
            pct = 100 * count / len(result.faults)
            writer.writerow([i, "".join(map(str, bits)), count - previous,
                             count, f"{pct:.2f}", *row])
            previous = count

    with (folder / "undetected.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["site", "stuck"])
        writer.writerows((f.site, f.stuck) for f in result.undetected)
