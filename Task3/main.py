"""CLI for Task 3 (Kakuro CSP).

# From the Final_AI repository root:
  python Task3/main.py Task3/puzzles/sample_9x9.txt       # solve + print
  python Task3/main.py --experiment                       # compare configurations -> results/
  python Task3/main.py --gui [puzzle.txt]                 # visualisation (needs pygame)
"""
from __future__ import annotations

import argparse, csv, glob, os, sys

D = os.path.dirname(os.path.abspath(__file__))
if D not in sys.path:
    sys.path.insert(0, D)

from models import KakuroPuzzle
from solver import KakuroSolver

CONFIGS = {
    "Backtracking (plain)":          dict(propagation="none", var_order="static", value_order="static"),
    "BT + Forward Checking + MRV":   dict(propagation="fc", var_order="mrv", value_order="static"),
    "BT + AC (GAC)":                 dict(propagation="ac", var_order="static", value_order="static"),
    "BT + AC + MRV":                 dict(propagation="ac", var_order="mrv", value_order="static"),
    "BT + AC + MRV/Degree + LCV":    dict(propagation="ac", var_order="mrv_degree", value_order="lcv"),
}


def run_experiment(time_limit: float = 20.0) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = []
    files = sorted(glob.glob(os.path.join(D, "puzzles", "*.txt")))
    for f in files:
        p = KakuroPuzzle.from_file(f)
        for name, cfg in CONFIGS.items():
            sol, st = KakuroSolver(p, time_limit=time_limit, **cfg).solve()
            ok = sol is not None and p.is_solution(sol)
            rows.append(dict(Puzzle=p.name, Cells=len(p.variables), Runs=len(p.runs), Config=name,
                             Solved=ok, TimedOut=(not ok and st.time_ms >= time_limit * 1000),
                             Nodes=st.nodes, Backtracks=st.backtracks, Revisions=st.revisions,
                             Prunings=st.prunings, TimeMs=round(st.time_ms, 2)))
            print(rows[-1])
    os.makedirs(os.path.join(D, "results"), exist_ok=True)
    with open(os.path.join(D, "results", "kakuro_results.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    pz = sorted({r["Puzzle"] for r in rows}, key=lambda s: [r["Cells"] for r in rows if r["Puzzle"] == s][0])
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for key, a, title in (("Nodes", ax[0], "Search nodes (log)"), ("TimeMs", ax[1], "Time ms (log)")):
        w = 0.16
        for i, cfg in enumerate(CONFIGS):
            vals = [max(next(r[key] for r in rows if r["Puzzle"] == q and r["Config"] == cfg), 0.1) for q in pz]
            a.bar([x + i * w for x in range(len(pz))], vals, w, label=cfg)
        a.set_xticks([x + 2 * w for x in range(len(pz))]); a.set_xticklabels(pz, fontsize=8)
        a.set_yscale("log"); a.set_title(title)
    ax[0].legend(fontsize=6)
    plt.tight_layout(); plt.savefig(os.path.join(D, "results", "kakuro_comparison.png"), dpi=150)
    print("saved results/")


def run_evaluation(per_size: int = 20, time_limit: float = 20.0) -> None:
    """Correctness / stability: many random solvable boards per size, best configuration."""
    import statistics, time
    from generator import generate
    cfg = CONFIGS["BT + AC + MRV/Degree + LCV"]
    out = []
    for size in (6, 8, 10, 12):
        times, nodes, ok_n, valid = [], [], 0, 0
        for s in range(100, 100 + per_size):
            p = generate(size, size, seed=s)
            sol, st = KakuroSolver(p, time_limit=time_limit, **cfg).solve()
            ok_n += sol is not None
            valid += bool(sol is not None and p.is_solution(sol))
            times.append(st.time_ms); nodes.append(st.nodes)
        out.append(dict(Size=f"{size}x{size}", Boards=per_size, Solved=ok_n, ValidSolutions=valid,
                        MedianTimeMs=round(statistics.median(times), 2), MaxTimeMs=round(max(times), 2),
                        MedianNodes=statistics.median(nodes), MaxNodes=max(nodes)))
        print(out[-1])
    os.makedirs(os.path.join(D, "results"), exist_ok=True)
    with open(os.path.join(D, "results", "kakuro_evaluation.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("puzzle", nargs="?", default=os.path.join(D, "puzzles", "sample_9x9.txt"))
    ap.add_argument("--experiment", action="store_true")
    ap.add_argument("--evaluate", action="store_true")
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--config", default="BT + AC + MRV/Degree + LCV", choices=list(CONFIGS))
    a = ap.parse_args()
    if a.experiment:
        return run_experiment()
    if a.evaluate:
        return run_evaluation()
    if a.gui:
        from gui import run_gui
        return run_gui(a.puzzle)
    p = KakuroPuzzle.from_file(a.puzzle)
    sol, st = KakuroSolver(p, **CONFIGS[a.config]).solve()
    print(p.format_solution(sol)); print(st, "valid:", sol is not None and p.is_solution(sol))


if __name__ == "__main__":
    main()
