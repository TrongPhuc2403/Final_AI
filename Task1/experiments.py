"""Experimental suite for Task 1: PySAT Glucose3 scaling and Min-Conflicts comparison."""

from __future__ import annotations

import csv
import os
import statistics
from dataclasses import dataclass
from typing import List, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from min_conflicts import MaxConflictMinConflictsSolver, StandardMinConflictsSolver
from sat_solver import GlucoseSATSolver


@dataclass
class SATExperimentRow:
    n: int
    num_vars: int
    num_clauses: int
    encode_time_ms: float
    solve_time_ms: float
    total_time_ms: float
    solved: bool


@dataclass
class MinConflictsSummaryRow:
    n: int
    algorithm: str
    trials: int
    success_count: int
    success_rate: float
    avg_steps: float
    median_steps: float
    avg_time_ms: float


class ExperimentRunner:
    """Runs and visualizes all experiments required for Task 1."""

    def __init__(self, output_dir: str = "results") -> None:
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def run_sat_experiments(
        self, n_values: Sequence[int] = (4, 6, 8, 10, 12, 16, 20, 25, 30, 40, 50, 60)
    ) -> List[SATExperimentRow]:
        """Run Glucose3 SAT solver across increasing values of N."""
        solver = GlucoseSATSolver()
        rows: List[SATExperimentRow] = []

        print("\n=== Experiment 1: Glucose3 SAT Solver (PySAT) ===")
        header = (
            f"{'N':>4} | {'Vars':>6} | {'Clauses':>10} | "
            f"{'Encode (ms)':>11} | {'Solve (ms)':>10} | {'Total (ms)':>10} | {'Valid'}"
        )
        print(header)
        print("-" * len(header))

        for n in n_values:
            res = solver.solve(n)
            row = SATExperimentRow(
                n=n,
                num_vars=res.num_vars,
                num_clauses=res.num_clauses,
                encode_time_ms=float(res.metadata["encode_time"]) * 1000.0,
                solve_time_ms=float(res.metadata["solve_time"]) * 1000.0,
                total_time_ms=res.elapsed_time * 1000.0,
                solved=res.solved,
            )
            rows.append(row)
            print(
                f"{row.n:>4} | {row.num_vars:>6} | {row.num_clauses:>10} | "
                f"{row.encode_time_ms:>11.3f} | {row.solve_time_ms:>10.3f} | "
                f"{row.total_time_ms:>10.3f} | {row.solved}"
            )

        csv_path = os.path.join(self.output_dir, "sat_results.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "N",
                    "NumVars",
                    "NumClauses",
                    "EncodeTimeMs",
                    "SolveTimeMs",
                    "TotalTimeMs",
                    "Solved",
                ]
            )
            for r in rows:
                writer.writerow(
                    [
                        r.n,
                        r.num_vars,
                        r.num_clauses,
                        f"{r.encode_time_ms:.4f}",
                        f"{r.solve_time_ms:.4f}",
                        f"{r.total_time_ms:.4f}",
                        r.solved,
                    ]
                )

        self._plot_sat_results(rows)
        return rows

    def run_min_conflicts_experiments(
        self,
        n_values: Sequence[int] = (8, 16, 32, 50, 100, 150, 200),
        trials: int = 20,
        max_steps: int = 5000,
    ) -> List[MinConflictsSummaryRow]:
        """Compare Standard Min-Conflicts vs Proposed Max-Conflict + Tabu."""
        summary_rows: List[MinConflictsSummaryRow] = []

        print("\n=== Experiment 2: Standard vs Max-Conflict + Tabu Min-Conflicts ===")
        print(f"(trials={trials} per N, max_steps={max_steps}, paired seeds 0..{trials - 1})")
        header = (
            f"{'N':>4} | {'Algorithm':<32} | {'Success':>8} | "
            f"{'Avg Steps':>10} | {'Med Steps':>10} | {'Avg Time (ms)':>13}"
        )
        print(header)
        print("-" * len(header))

        for n in n_values:
            for solver_cls in (StandardMinConflictsSolver, MaxConflictMinConflictsSolver):
                steps_list: List[int] = []
                times_ms: List[float] = []
                success_count = 0
                algo_name = solver_cls(max_steps=max_steps, seed=0).name

                for seed in range(trials):
                    solver = solver_cls(max_steps=max_steps, seed=seed)
                    res = solver.solve(n)
                    if res.solved:
                        success_count += 1
                        steps_list.append(res.steps)
                        times_ms.append(res.elapsed_time * 1000.0)

                avg_steps = statistics.mean(steps_list) if steps_list else float("nan")
                med_steps = statistics.median(steps_list) if steps_list else float("nan")
                avg_time = statistics.mean(times_ms) if times_ms else float("nan")
                success_rate = 100.0 * success_count / trials

                row = MinConflictsSummaryRow(
                    n=n,
                    algorithm=algo_name,
                    trials=trials,
                    success_count=success_count,
                    success_rate=success_rate,
                    avg_steps=avg_steps,
                    median_steps=med_steps,
                    avg_time_ms=avg_time,
                )
                summary_rows.append(row)
                print(
                    f"{row.n:>4} | {row.algorithm:<32} | {row.success_rate:>7.1f}% | "
                    f"{row.avg_steps:>10.2f} | {row.median_steps:>10.1f} | {row.avg_time_ms:>13.3f}"
                )

        csv_path = os.path.join(self.output_dir, "min_conflicts_results.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "N",
                    "Algorithm",
                    "Trials",
                    "SuccessCount",
                    "SuccessRatePct",
                    "AvgSteps",
                    "MedianSteps",
                    "AvgTimeMs",
                ]
            )
            for r in summary_rows:
                writer.writerow(
                    [
                        r.n,
                        r.algorithm,
                        r.trials,
                        r.success_count,
                        f"{r.success_rate:.2f}",
                        f"{r.avg_steps:.2f}",
                        f"{r.median_steps:.1f}",
                        f"{r.avg_time_ms:.4f}",
                    ]
                )

        self._plot_min_conflicts_results(summary_rows)
        return summary_rows

    def generate_solution_illustrations(self, n: int = 8, seed: int = 42) -> str:
        """Render and save a visual chessboard illustration of N-Queens solutions."""
        solvers = [
            GlucoseSATSolver(),
            StandardMinConflictsSolver(max_steps=5000, seed=seed),
            MaxConflictMinConflictsSolver(max_steps=5000, seed=seed),
        ]

        fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
        for ax, solver in zip(axes, solvers):
            res = solver.solve(n)
            board_grid = [[(r + c) % 2 for c in range(n)] for r in range(n)]
            ax.imshow(board_grid, cmap="YlOrBr", vmin=-0.3, vmax=1.5)

            if res.board is not None:
                for col, row in enumerate(res.board.queens):
                    ax.text(
                        col,
                        row,
                        "Q",
                        ha="center",
                        va="center",
                        fontsize=16,
                        fontweight="bold",
                        color="#1a1a1a",
                    )

            subtitle = (
                f"Clauses: {res.num_clauses}"
                if res.num_clauses > 0
                else f"Steps: {res.steps}"
            )
            ax.set_title(
                f"{res.algorithm}\n({subtitle}, {res.elapsed_time * 1000:.3f} ms)",
                fontsize=10,
            )
            ax.set_xticks(range(n))
            ax.set_yticks(range(n))
            ax.set_xlabel("Column")
            ax.set_ylabel("Row")

        fig.suptitle(f"N-Queens Solution Illustration (N = {n})", fontsize=13, fontweight="bold")
        fig.tight_layout()
        out_path = os.path.join(self.output_dir, f"solution_n{n}.png")
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        return out_path

    def _plot_sat_results(self, rows: List[SATExperimentRow]) -> None:
        ns = [r.n for r in rows]
        clauses = [r.num_clauses for r in rows]
        solve_times = [r.solve_time_ms for r in rows]
        total_times = [r.total_time_ms for r in rows]

        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

        axes[0].plot(ns, clauses, marker="o", linewidth=2, color="#1f77b4")
        axes[0].set_title("CNF Clause Count vs Board Size N")
        axes[0].set_xlabel("Board Size (N)")
        axes[0].set_ylabel("Number of CNF Clauses")
        axes[0].grid(True, linestyle="--", alpha=0.5)

        axes[1].plot(ns, solve_times, marker="o", linewidth=2, label="Glucose3 Solve Time", color="#2ca02c")
        axes[1].plot(ns, total_times, marker="s", linewidth=2, linestyle="--", label="Total Time (Encode + Solve)", color="#ff7f0e")
        axes[1].set_title("Glucose3 Runtime vs Board Size N")
        axes[1].set_xlabel("Board Size (N)")
        axes[1].set_ylabel("Time (ms)")
        axes[1].legend()
        axes[1].grid(True, linestyle="--", alpha=0.5)

        fig.tight_layout()
        fig.savefig(os.path.join(self.output_dir, "sat_performance.png"), dpi=150)
        plt.close(fig)

    def _plot_min_conflicts_results(self, rows: List[MinConflictsSummaryRow]) -> None:
        std_rows = [r for r in rows if r.algorithm == "Standard Min-Conflicts"]
        prop_rows = [r for r in rows if r.algorithm == "Max-Conflict + Tabu Min-Conflicts"]

        ns = [r.n for r in std_rows]

        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

        axes[0].plot(ns, [r.avg_steps for r in std_rows], marker="o", linewidth=2, label="Standard Min-Conflicts")
        axes[0].plot(ns, [r.avg_steps for r in prop_rows], marker="s", linewidth=2, label="Max-Conflict + Tabu (Proposed)")
        axes[0].set_title("Average Steps to Solution")
        axes[0].set_xlabel("Board Size (N)")
        axes[0].set_ylabel("Average Steps")
        axes[0].legend()
        axes[0].grid(True, linestyle="--", alpha=0.5)

        axes[1].plot(ns, [r.avg_time_ms for r in std_rows], marker="o", linewidth=2, label="Standard Min-Conflicts")
        axes[1].plot(ns, [r.avg_time_ms for r in prop_rows], marker="s", linewidth=2, label="Max-Conflict + Tabu (Proposed)")
        axes[1].set_title("Average Runtime to Solution")
        axes[1].set_xlabel("Board Size (N)")
        axes[1].set_ylabel("Time (ms)")
        axes[1].legend()
        axes[1].grid(True, linestyle="--", alpha=0.5)

        fig.tight_layout()
        fig.savefig(os.path.join(self.output_dir, "min_conflicts_comparison.png"), dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    runner = ExperimentRunner(output_dir=os.path.join(base_dir, "results"))
    runner.run_sat_experiments()
    runner.run_min_conflicts_experiments()
