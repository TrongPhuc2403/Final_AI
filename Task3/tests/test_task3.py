import os, sys, glob, unittest
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, D)
from models import KakuroPuzzle
from solver import KakuroSolver, combos
from generator import generate
from main import CONFIGS


class TestKakuro(unittest.TestCase):
    def test_combos(self):
        self.assertEqual(len(combos(2, 17)), 1)       # {8,9}
        self.assertEqual(len(combos(3, 6)), 1)        # {1,2,3}
        self.assertEqual(combos(2, 20), ())

    def test_parse_roundtrip(self):
        p = generate(6, 6, seed=1)
        q = KakuroPuzzle.from_text(p.to_text())
        self.assertEqual(p.to_text(), q.to_text())
        self.assertEqual(len(p.runs), len(q.runs))

    def test_all_configs_solve_small(self):
        p = KakuroPuzzle.from_file(os.path.join(D, "puzzles", "sample_6x6.txt"))
        for name, cfg in CONFIGS.items():
            sol, _ = KakuroSolver(p, **cfg).solve()
            self.assertTrue(sol is not None and p.is_solution(sol), name)

    def test_all_samples_ac(self):
        for f in glob.glob(os.path.join(D, "puzzles", "*.txt")):
            p = KakuroPuzzle.from_file(f)
            sol, _ = KakuroSolver(p, **CONFIGS["BT + AC + MRV/Degree + LCV"]).solve()
            self.assertTrue(sol is not None and p.is_solution(sol), f)

    def test_official_pdf_challenge(self):
        path = os.path.join(D, "puzzles", "official_9x9.txt")
        p = KakuroPuzzle.from_file(path)
        self.assertEqual((p.rows, p.cols), (9, 9))
        self.assertEqual(len(p.variables), 48)
        self.assertEqual(len(p.runs), 26)
        sol, stats = KakuroSolver(
            p, time_limit=20, **CONFIGS["BT + AC + MRV/Degree + LCV"]
        ).solve()
        self.assertIsNotNone(sol)
        self.assertTrue(p.is_solution(sol))
        self.assertTrue(stats.solved)

    def test_unsolvable(self):
        p = KakuroPuzzle.from_text("# 3\\ #\n\\17 . .\n")   # col1 forces 3, but 2 cells summing to 17 need 8/9
        sol, st = KakuroSolver(p).solve()
        self.assertIsNone(sol)

    def test_stability_seeds(self):
        for s in range(10, 16):
            p = generate(8, 8, seed=s)
            sol, _ = KakuroSolver(p).solve()
            self.assertTrue(sol is not None and p.is_solution(sol), s)


if __name__ == "__main__":
    unittest.main()
