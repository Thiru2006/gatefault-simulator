"""GateFault command-line interface."""
import argparse
from pathlib import Path

from .analysis import analyze
from .packed import analyze_packed
from .circuit import load_circuit
from .patterns import custom, exhaustive, random_patterns
from .report import export, label
from .simulator import Simulator


def main():
    p = argparse.ArgumentParser(prog="gatefault", description="Simulate stuck-at faults")
    p.add_argument("--circuit", type=Path, required=True, help="JSON netlist")
    p.add_argument("--mode", choices=["exhaustive", "random", "custom"], required=True)
    p.add_argument("--patterns", type=int, help="Random pattern count")
    p.add_argument("--seed", type=int, help="Random seed")
    p.add_argument("--vectors", nargs="+", help="Custom binary strings")
    p.add_argument("--engine", choices=["serial", "packed"], default="serial")
    p.add_argument("--out", type=Path, help="New directory for CSV files")
    args = p.parse_args()

    if args.mode == "random":
        if args.patterns is None or args.seed is None:
            p.error("random mode requires --patterns and --seed")
    elif args.patterns is not None or args.seed is not None:
        p.error("--patterns and --seed require random mode")
    if (args.mode == "custom") != bool(args.vectors):
        p.error("supply --vectors exactly when using custom mode")

    try:
        circuit = load_circuit(args.circuit)
        width = len(circuit.inputs)
        if args.mode == "random":
            source = random_patterns(width, args.patterns, args.seed)
        elif args.mode == "custom":
            source = custom(width, args.vectors)
        else:
            source = exhaustive(width)

        engine = analyze_packed if args.engine == "packed" else analyze
        result = engine(Simulator(circuit), source)
        summary = dict(
            circuit=circuit.name, engine=args.engine, mode=args.mode, seed=args.seed,
            inputs=" ".join(circuit.inputs), patterns=len(result.vectors),
            faults=len(result.faults), events=sum(map(sum, result.matrix)),
            detected=len(result.detected), undetected=len(result.undetected),
            coverage_pct=f"{result.coverage:.2f}",
        )
        if args.out:
            export(args.out, summary, result)
    except (ValueError, OSError) as exc:
        p.error(str(exc))

    print(f"{circuit.name} | {args.engine} | {args.mode} | {len(result.vectors)} patterns")
    print(f"Detected {len(result.detected)}/{len(result.faults)} faults "
          f"({result.coverage:.2f}%) | {summary['events']} detection events")
    print("Undetected:", ", ".join(map(label, result.undetected)) or "none")
    if args.out:
        print("Reports:", args.out)


if __name__ == "__main__":
    main()
