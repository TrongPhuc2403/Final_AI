"""Unit tests for Task 1 N-Queens solvers."""

from __future__ import annotations

import os
import sys
import unittest

TASK1_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TASK1_DIR not in sys.path:
    sys.path.insert(0, TASK1_DIR)

from min_conflicts import MaxConflictMinConflictsSolver, StandardMinConflictsSolver
from models import NQueensBoard
from sat_solver import GlucoseSATSolver, PropositionalNQueensEncoder


class TestNQueensBoard(unittest.TestCase):
    def test_valid_board_4(self) -> None:
        board = NQueensBoard(4, [1, 3, 0, 2])
        self.assertTrue(board.is_valid())
        self.assertEqual(board.count_total_conflicts(), 0)

    def test_invalid_board_conflicts(self) -> None:
        board = NQueensBoard(4, [0, 1, 2, 3])
        self.assertFalse(board.is_valid())
        self.assertGreater(board.count_total_conflicts(), 0)


class TestPropositionalEncoderAndSAT(unittest.TestCase):
    def test_variable_mapping_roundtrip(self) -> None:
        encoder = PropositionalNQueensEncoder(8)
        for r in range(8):
            for c in range(8):
                v = encoder.var(r, c)
                self.assertEqual(encoder.coords(v), (r, c))

    def test_clause_count_n4(self) -> None:
        encoder = PropositionalNQueensEncoder(4)
        clauses = encoder.encode()
        # N=4:
        # row_alo = 4
        # row_amo = 4 * C(4,2) = 24
        # col_amo = 4 * C(4,2) = 24
        # main_diag = 2*C(2,2) + 2*C(3,2) + C(4,2) = 2 + 6 + 6 = 14
        # anti_diag = 14
        # total = 4 + 24 + 24 + 14 + 14 = 80
        self.assertEqual(len(clauses), 80)

    def test_glucose3_solves_multiple_n(self) -> None:
        solver = GlucoseSATSolver()
        for n in (4, 5, 8, 12):
            res = solver.solve(n)
            self.assertTrue(res.solved, f"Glucose3 failed for N={n}")
            self.assertIsNotNone(res.board)
            self.assertTrue(res.board.is_valid())


class TestMinConflictsSolvers(unittest.TestCase):
    def test_standard_min_conflicts_solves(self) -> None:
        for n in (4, 8, 16, 50):
            solver = StandardMinConflictsSolver(max_steps=5000, seed=42)
            res = solver.solve(n)
            self.assertTrue(res.solved, f"Standard Min-Conflicts failed for N={n}")
            self.assertIsNotNone(res.board)
            self.assertTrue(res.board.is_valid())

    def test_proposed_min_conflicts_solves(self) -> None:
        for n in (4, 8, 16, 50):
            solver = MaxConflictMinConflictsSolver(max_steps=5000, seed=42)
            res = solver.solve(n)
            self.assertTrue(res.solved, f"Proposed Min-Conflicts failed for N={n}")
            self.assertIsNotNone(res.board)
            self.assertTrue(res.board.is_valid())


if __name__ == "__main__":
    unittest.main()
