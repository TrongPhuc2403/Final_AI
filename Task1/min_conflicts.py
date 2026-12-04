"""Standard Min-Conflicts and Proposed Heuristic Min-Conflicts solvers for N-Queens."""

from __future__ import annotations

import random
import time
from abc import abstractmethod
from typing import List, Optional

from models import NQueensBoard, NQueensSolver, SolveResult


class BaseMinConflictsSolver(NQueensSolver):
    """Base class for Min-Conflicts local search on the N-Queens problem.

    Maintains one queen per column and tracks row/diagonal occupancy counts in
    O(1) time per lookup/update. Subclasses differ only in how they select the
    next conflicted variable (column) to repair.
    """

    def __init__(
        self,
        max_steps: int = 10_000,
        seed: Optional[int] = None,
    ) -> None:
        if max_steps < 1:
            raise ValueError(f"max_steps must be >= 1, got {max_steps}")
        self.max_steps = max_steps
        self.seed = seed

    def _initialize_board(
        self, n: int, rng: random.Random
    ) -> tuple[List[int], List[int], List[int], List[int]]:
        """Create a random complete assignment (one queen per column) and counters."""
        queens = [rng.randrange(n) for _ in range(n)]
        row_counts = [0] * n
        main_diag_counts = [0] * (2 * n - 1)
        anti_diag_counts = [0] * (2 * n - 1)

        for col, row in enumerate(queens):
            row_counts[row] += 1
            main_diag_counts[row - col + n - 1] += 1
            anti_diag_counts[row + col] += 1

        return queens, row_counts, main_diag_counts, anti_diag_counts

    @staticmethod
    def _queen_conflicts(
        col: int,
        row: int,
        n: int,
        row_counts: List[int],
        main_diag_counts: List[int],
        anti_diag_counts: List[int],
    ) -> int:
        """Return the number of other queens attacking (row, col) when placed there."""
        return (
            (row_counts[row] - 1)
            + (main_diag_counts[row - col + n - 1] - 1)
            + (anti_diag_counts[row + col] - 1)
        )

    @staticmethod
    def _candidate_conflicts(
        col: int,
        candidate_row: int,
        current_row: int,
        n: int,
        row_counts: List[int],
        main_diag_counts: List[int],
        anti_diag_counts: List[int],
    ) -> int:
        """Return conflicts at (candidate_row, col) if queen in `col` moves there."""
        if candidate_row == current_row:
            return BaseMinConflictsSolver._queen_conflicts(
                col, current_row, n, row_counts, main_diag_counts, anti_diag_counts
            )
        return (
            row_counts[candidate_row]
            + main_diag_counts[candidate_row - col + n - 1]
            + anti_diag_counts[candidate_row + col]
        )

    def _best_row_for_column(
        self,
        col: int,
        queens: List[int],
        row_counts: List[int],
        main_diag_counts: List[int],
        anti_diag_counts: List[int],
        rng: random.Random,
    ) -> int:
        """Select a row in `col` that minimizes conflicts (random tie-breaking)."""
        n = len(queens)
        current_row = queens[col]
        min_conf = n * 3
        best_rows: List[int] = []

        for r in range(n):
            c = self._candidate_conflicts(
                col, r, current_row, n, row_counts, main_diag_counts, anti_diag_counts
            )
            if c < min_conf:
                min_conf = c
                best_rows = [r]
            elif c == min_conf:
                best_rows.append(r)

        return rng.choice(best_rows)

    @abstractmethod
    def _select_variable(
        self,
        conflicted_cols: List[int],
        queens: List[int],
        row_counts: List[int],
        main_diag_counts: List[int],
        anti_diag_counts: List[int],
        last_col: Optional[int],
        rng: random.Random,
    ) -> int:
        """Select one conflicted column to repair at the current step."""

    def solve(self, n: int) -> SolveResult:
        if n < 4 and n != 1:
            return SolveResult(
                n=n,
                algorithm=self.name,
                solved=False,
                board=None,
                elapsed_time=0.0,
                steps=0,
                metadata={"reason": "No solution exists for N in {2, 3}."},
            )

        t_start = time.perf_counter()
        rng = random.Random(self.seed)
        queens, row_counts, main_diag_counts, anti_diag_counts = (
            self._initialize_board(n, rng)
        )

        last_col: Optional[int] = None
        steps = 0

        for step in range(1, self.max_steps + 1):
            conflicted_cols = [
                c
                for c in range(n)
                if self._queen_conflicts(
                    c, queens[c], n, row_counts, main_diag_counts, anti_diag_counts
                )
                > 0
            ]

            if not conflicted_cols:
                elapsed = time.perf_counter() - t_start
                board = NQueensBoard(n, queens)
                return SolveResult(
                    n=n,
                    algorithm=self.name,
                    solved=board.is_valid(),
                    board=board,
                    elapsed_time=elapsed,
                    steps=steps,
                    metadata={"max_steps": self.max_steps, "seed": self.seed},
                )

            col = self._select_variable(
                conflicted_cols,
                queens,
                row_counts,
                main_diag_counts,
                anti_diag_counts,
                last_col,
                rng,
            )

            old_row = queens[col]
            new_row = self._best_row_for_column(
                col, queens, row_counts, main_diag_counts, anti_diag_counts, rng
            )

            if new_row != old_row:
                row_counts[old_row] -= 1
                main_diag_counts[old_row - col + n - 1] -= 1
                anti_diag_counts[old_row + col] -= 1

                queens[col] = new_row
                row_counts[new_row] += 1
                main_diag_counts[new_row - col + n - 1] += 1
                anti_diag_counts[new_row + col] += 1

            last_col = col
            steps = step

        # Final check after max_steps
        elapsed = time.perf_counter() - t_start
        board = NQueensBoard(n, queens)
        solved = board.is_valid()
        return SolveResult(
            n=n,
            algorithm=self.name,
            solved=solved,
            board=board if solved else None,
            elapsed_time=elapsed,
            steps=steps,
            metadata={"max_steps": self.max_steps, "seed": self.seed},
        )


class StandardMinConflictsSolver(BaseMinConflictsSolver):
    """Standard Min-Conflicts (Lecture 08): picks a conflicted variable uniformly at random."""

    @property
    def name(self) -> str:
        return "Standard Min-Conflicts"

    def _select_variable(
        self,
        conflicted_cols: List[int],
        queens: List[int],
        row_counts: List[int],
        main_diag_counts: List[int],
        anti_diag_counts: List[int],
        last_col: Optional[int],
        rng: random.Random,
    ) -> int:
        return rng.choice(conflicted_cols)


class MaxConflictMinConflictsSolver(BaseMinConflictsSolver):
    """Proposed Heuristic Min-Conflicts: Max-Conflict variable selection with 1-step tabu.

    At each step, selects the conflicted column with the highest current conflict
    count (excluding the immediately previously moved column when other conflicted
    columns exist, preventing 2-cycles). Ties are broken uniformly at random.
    """

    @property
    def name(self) -> str:
        return "Max-Conflict + Tabu Min-Conflicts"

    def _select_variable(
        self,
        conflicted_cols: List[int],
        queens: List[int],
        row_counts: List[int],
        main_diag_counts: List[int],
        anti_diag_counts: List[int],
        last_col: Optional[int],
        rng: random.Random,
    ) -> int:
        n = len(queens)
        candidates = (
            [c for c in conflicted_cols if c != last_col]
            if last_col is not None and len(conflicted_cols) > 1
            else conflicted_cols
        )

        max_conf = -1
        best_cols: List[int] = []
        for c in candidates:
            conf = self._queen_conflicts(
                c, queens[c], n, row_counts, main_diag_counts, anti_diag_counts
            )
            if conf > max_conf:
                max_conf = conf
                best_cols = [c]
            elif conf == max_conf:
                best_cols.append(c)

        return rng.choice(best_cols)
