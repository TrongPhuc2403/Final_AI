"""Core data models and abstract solver interface for the N-Queens problem."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional


class NQueensBoard:
    """Represents an N x N chessboard with N queens (at most one per column).

    Attributes:
        n: Board dimension (number of queens).
        queens: List of length n where queens[col] is the row index (0-based)
            of the queen in column `col`, or -1 if no queen is placed.
    """

    def __init__(self, n: int, queens: Optional[List[int]] = None) -> None:
        if n < 1:
            raise ValueError(f"Board size N must be >= 1, got {n}")
        self.n = n
        if queens is None:
            self.queens = [-1] * n
        else:
            if len(queens) != n:
                raise ValueError(f"Expected {n} queen positions, got {len(queens)}")
            self.queens = list(queens)

    def is_valid(self) -> bool:
        """Return True if all N queens are placed and no two attack each other."""
        if len(self.queens) != self.n:
            return False

        seen_rows = set()
        seen_main_diag = set()
        seen_anti_diag = set()

        for col, row in enumerate(self.queens):
            if not (0 <= row < self.n):
                return False
            main_diag = row - col
            anti_diag = row + col
            if (
                row in seen_rows
                or main_diag in seen_main_diag
                or anti_diag in seen_anti_diag
            ):
                return False
            seen_rows.add(row)
            seen_main_diag.add(main_diag)
            seen_anti_diag.add(anti_diag)

        return True

    def count_total_conflicts(self) -> int:
        """Count the total number of attacking queen pairs on the board."""
        conflicts = 0
        for c1 in range(self.n):
            r1 = self.queens[c1]
            if r1 < 0:
                continue
            for c2 in range(c1 + 1, self.n):
                r2 = self.queens[c2]
                if r2 < 0:
                    continue
                if r1 == r2 or abs(r1 - r2) == abs(c1 - c2):
                    conflicts += 1
        return conflicts

    def to_matrix(self) -> List[List[int]]:
        """Convert board to an N x N binary matrix (1 = queen, 0 = empty)."""
        matrix = [[0] * self.n for _ in range(self.n)]
        for col, row in enumerate(self.queens):
            if 0 <= row < self.n:
                matrix[row][col] = 1
        return matrix

    def format_board(self, max_display: int = 20) -> str:
        """Return a human-readable ASCII representation of the board."""
        if self.n > max_display:
            return (
                f"<NQueensBoard N={self.n}, valid={self.is_valid()}, "
                f"queens[:10]={self.queens[:10]}...>"
            )
        lines = []
        for row in range(self.n):
            cells = ["Q" if self.queens[col] == row else "." for col in range(self.n)]
            lines.append(" ".join(cells))
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.format_board()


@dataclass
class SolveResult:
    """Standardized result returned by any NQueensSolver."""

    n: int
    algorithm: str
    solved: bool
    board: Optional[NQueensBoard]
    elapsed_time: float
    steps: int = 0
    num_vars: int = 0
    num_clauses: int = 0
    metadata: Dict[str, object] = field(default_factory=dict)


class NQueensSolver(ABC):
    """Abstract base class for all N-Queens solvers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name of the solver."""

    @abstractmethod
    def solve(self, n: int) -> SolveResult:
        """Solve the N-Queens problem for board size `n`."""
