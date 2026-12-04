"""Propositional Logic encoding and Glucose3 SAT solver for the N-Queens problem."""

from __future__ import annotations

import time
from typing import Dict, List, Sequence, Tuple

from pysat.solvers import Glucose3

from models import NQueensBoard, NQueensSolver, SolveResult


class PropositionalNQueensEncoder:
    """Encodes the N-Queens problem into Conjunctive Normal Form (CNF) clauses.

    Each square (row, col) with 0 <= row, col < N is assigned a propositional
    variable X_{row, col} mapped to a 1-based integer ID:
        var(row, col) = row * N + col + 1.
    """

    def __init__(self, n: int) -> None:
        if n < 1:
            raise ValueError(f"Board size N must be >= 1, got {n}")
        self.n = n
        self.num_vars = n * n
        self.clauses: List[List[int]] = []
        self._breakdown: Dict[str, int] = {}

    def var(self, row: int, col: int) -> int:
        """Return the 1-based DIMACS variable ID for square (row, col)."""
        return row * self.n + col + 1

    def coords(self, var_id: int) -> Tuple[int, int]:
        """Inverse mapping from 1-based DIMACS variable ID to (row, col)."""
        idx = var_id - 1
        return divmod(idx, self.n)

    def _add_at_most_one(self, variables: Sequence[int]) -> int:
        """Add pairwise negation clauses (~x_i OR ~x_j) for a group of variables."""
        added = 0
        length = len(variables)
        for i in range(length):
            vi = -variables[i]
            for j in range(i + 1, length):
                self.clauses.append([vi, -variables[j]])
                added += 1
        return added

    def encode(self) -> List[List[int]]:
        """Discover all N-Queens constraints and convert them to CNF clauses."""
        self.clauses = []
        n = self.n

        # 1. Row constraints: at least one queen and at most one queen per row.
        row_alo = 0
        row_amo = 0
        for r in range(n):
            row_vars = [self.var(r, c) for c in range(n)]
            self.clauses.append(row_vars)
            row_alo += 1
            row_amo += self._add_at_most_one(row_vars)

        # 2. Column constraints: at most one queen per column.
        col_amo = 0
        for c in range(n):
            col_vars = [self.var(r, c) for r in range(n)]
            col_amo += self._add_at_most_one(col_vars)

        # 3. Main diagonal constraints (row - col = d).
        main_diag_amo = 0
        for d in range(-(n - 2), n - 1):
            diag_vars = [
                self.var(r, r - d)
                for r in range(n)
                if 0 <= r - d < n
            ]
            main_diag_amo += self._add_at_most_one(diag_vars)

        # 4. Anti-diagonal constraints (row + col = s).
        anti_diag_amo = 0
        for s in range(1, 2 * n - 2):
            diag_vars = [
                self.var(r, s - r)
                for r in range(n)
                if 0 <= s - r < n
            ]
            anti_diag_amo += self._add_at_most_one(diag_vars)

        self._breakdown = {
            "row_at_least_one": row_alo,
            "row_at_most_one": row_amo,
            "col_at_most_one": col_amo,
            "main_diag_at_most_one": main_diag_amo,
            "anti_diag_at_most_one": anti_diag_amo,
        }
        return self.clauses

    def clause_breakdown(self) -> Dict[str, int]:
        """Return the number of CNF clauses generated per constraint category."""
        return dict(self._breakdown)

    def decode_model(self, model: Sequence[int]) -> NQueensBoard:
        """Convert a satisfying SAT assignment into an NQueensBoard."""
        queens = [-1] * self.n
        for lit in model:
            if 0 < lit <= self.num_vars:
                row, col = self.coords(lit)
                queens[col] = row
        return NQueensBoard(self.n, queens)


class GlucoseSATSolver(NQueensSolver):
    """Solves the N-Queens problem using PySAT's Glucose3 SAT solver."""

    @property
    def name(self) -> str:
        return "Glucose3 (PySAT)"

    def solve(self, n: int) -> SolveResult:
        t_start = time.perf_counter()
        encoder = PropositionalNQueensEncoder(n)
        clauses = encoder.encode()
        t_encoded = time.perf_counter()

        solver = Glucose3()
        try:
            solver.append_formula(clauses)
            t_loaded = time.perf_counter()
            satisfiable = solver.solve()
            t_solved = time.perf_counter()

            board = encoder.decode_model(solver.get_model()) if satisfiable else None
        finally:
            solver.delete()

        encode_time = t_encoded - t_start
        solve_time = t_solved - t_loaded
        total_time = t_solved - t_start

        return SolveResult(
            n=n,
            algorithm=self.name,
            solved=bool(satisfiable and board is not None and board.is_valid()),
            board=board,
            elapsed_time=total_time,
            steps=0,
            num_vars=encoder.num_vars,
            num_clauses=len(clauses),
            metadata={
                "encode_time": encode_time,
                "solve_time": solve_time,
                "breakdown": encoder.clause_breakdown(),
            },
        )
