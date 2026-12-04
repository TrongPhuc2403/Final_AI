"""CLI entry point for Task 1: N-Queens (Propositional Logic SAT & Min-Conflicts)."""

from __future__ import annotations

import argparse
import os
import sys

# Ensure Task1 directory is on sys.path when invoked from any working directory.
TASK1_DIR = os.path.dirname(os.path.abspath(__file__))
if TASK1_DIR not in sys.path:
    sys.path.insert(0, TASK1_DIR)

from experiments import ExperimentRunner
from min_conflicts import MaxConflictMinConflictsSolver, StandardMinConflictsSolver
from sat_solver import GlucoseSATSolver


def run_demo(n: int, seed: int, max_steps: int) -> None:
    """Solve N-Queens for a given N using all three solvers and display results."""
    solvers = [
        GlucoseSATSolver(),
        StandardMinConflictsSolver(max_steps=max_steps, seed=seed),
        MaxConflictMinConflictsSolver(max_steps=max_steps, seed=seed),
    ]

    print(f"=== N-Queens Demo (N={n}, seed={seed}) ===")
    for solver in solvers:
        result = solver.solve(n)
        print(f"\n[{result.algorithm}]")
        print(f"  Solved: {result.solved}")
        print(f"  Time  : {result.elapsed_time * 1000:.3f} ms")
        if result.num_clauses > 0:
            print(f"  Vars  : {result.num_vars}, Clauses: {result.num_clauses}")
            print(f"  Breakdown: {result.metadata.get('breakdown')}")
        else:
            print(f"  Steps : {result.steps}")
        if result.board is not None:
            print(result.board.format_board())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Task 1: N-Queens Solver (Glucose3 SAT & Min-Conflicts)"
    )
    parser.add_argument(
        "--n",
        type=int,
        default=8,
        help="Board size N for single-instance demo (default: 8).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for Min-Conflicts solvers (default: 42).",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=5000,
        help="Maximum steps for Min-Conflicts solvers (default: 5000).",
    )
    parser.add_argument(
        "--experiment",
        action="store_true",
        help="Run full experiments (Requirements 2 & 3) and save CSVs/plots.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.experiment:
        runner = ExperimentRunner(output_dir=os.path.join(TASK1_DIR, "results"))
        runner.run_sat_experiments()
        runner.run_min_conflicts_experiments()
        runner.generate_solution_illustrations(n=8, seed=args.seed)
    else:
        run_demo(n=args.n, seed=args.seed, max_steps=args.max_steps)


if __name__ == "__main__":
    main()
