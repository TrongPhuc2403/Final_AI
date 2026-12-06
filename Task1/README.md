# Task 1: Local Search & Propositional Logic — N-Queens Problem

## 1. Project Structure (Object-Oriented Design)

```text
Task1/
├── models.py          # NQueensBoard, SolveResult, NQueensSolver (ABC)
├── sat_solver.py      # PropositionalNQueensEncoder, GlucoseSATSolver
├── min_conflicts.py   # BaseMinConflictsSolver, StandardMinConflictsSolver, MaxConflictMinConflictsSolver
├── experiments.py     # ExperimentRunner (CSV export + Matplotlib charts)
├── main.py            # CLI entry point (demo & experiment modes)
├── tests/
│   └── test_task1.py  # Unit tests
└── results/
    ├── sat_results.csv
    ├── sat_performance.png
    ├── min_conflicts_results.csv
    └── min_conflicts_comparison.png
```

---

## 2. Requirement 1: Propositional Logic Formulation & CNF Conversion

### 2.1. Propositional Variables
For an $N \times N$ chessboard, each square $(r, c)$ with $0 \le r, c < N$ is assigned a Boolean variable $X_{r,c} \in \{\text{True}, \text{False}\}$:
- $X_{r,c} = \text{True}$: a queen is placed at row $r$, column $c$.
- $X_{r,c} = \text{False}$: square $(r, c)$ is empty.

For SAT solver input (DIMACS format), each $(r, c)$ is bijectively mapped to a 1-based integer variable ID:
$$\text{var}(r, c) = r \cdot N + c + 1 \in \{1, 2, \dots, N^2\}$$

### 2.2. Constraint Discovery Algorithm
To guarantee that $N$ queens are placed without attacking each other, we systematically traverse the four geometric lines of attack on the chessboard:

1. **Rows ($r = 0 \dots N-1$)**:
   - **At least one queen per row**: $\bigvee_{c=0}^{N-1} X_{r,c}$
   - **At most one queen per row**: for every pair $0 \le c_1 < c_2 < N$, $\neg(X_{r,c_1} \land X_{r,c_2})$
2. **Columns ($c = 0 \dots N-1$)**:
   - **At most one queen per column**: for every pair $0 \le r_1 < r_2 < N$, $\neg(X_{r_1,c} \land X_{r_2,c})$
   - *(Note: Combined with $N$ rows each having $\ge 1$ queen, at-most-one per column implies every column also has exactly one queen.)*
3. **Main Diagonals ($r - c = d$, for $d \in [-(N-2), N-2]$)**:
   - Collect all squares $(r, c)$ with $r - c = d$ and $0 \le r, c < N$.
   - For every pair of distinct squares $(r_1, c_1), (r_2, c_2)$ on the same main diagonal, $\neg(X_{r_1,c_1} \land X_{r_2,c_2})$.
4. **Anti-Diagonals ($r + c = s$, for $s \in [1, 2N-3]$)**:
   - Collect all squares $(r, c)$ with $r + c = s$ and $0 \le r, c < N$.
   - For every pair of distinct squares $(r_1, c_1), (r_2, c_2)$ on the same anti-diagonal, $\neg(X_{r_1,c_1} \land X_{r_2,c_2})$.

### 2.3. Conversion to Conjunctive Normal Form (CNF)
- **At-least-one** constraints are already disjunctions of positive literals:
  $$(X_{r,0} \lor X_{r,1} \lor \dots \lor X_{r,N-1})$$
- **At-most-one** (mutual exclusion) constraints of the form $\neg(A \land B)$ are converted via **De Morgan's Law** into 2-literal CNF clauses:
  $$\neg(X_{r_1,c_1} \land X_{r_2,c_2}) \equiv (\neg X_{r_1,c_1} \lor \neg X_{r_2,c_2})$$
  (equivalently, implication $X_{r_1,c_1} \rightarrow \neg X_{r_2,c_2}$ becomes $\neg X_{r_1,c_1} \lor \neg X_{r_2,c_2}$).

Total number of CNF clauses for board size $N$:
$$C(N) = N + 2N\binom{N}{2} + 4\sum_{k=2}^{N-1}\binom{k}{2} + 2\binom{N}{2}$$
which grows as $O(N^3)$ (e.g., $C(4) = 80$, $C(8) = 736$, $C(60) = 352{,}880$).

---

## 3. Requirement 2: PySAT Glucose3 Experiments

Run with `python main.py --experiment`. Results are saved in [`results/sat_results.csv`](results/sat_results.csv) and [`results/sat_performance.png`](results/sat_performance.png):

| $N$ | Variables ($N^2$) | CNF Clauses | Encode Time (ms) | Glucose3 Solve Time (ms) | Total Time (ms) | Valid |
|---:|---:|---:|---:|---:|---:|:---:|
| 4 | 16 | 80 | 0.084 | 0.034 | 0.251 | True |
| 6 | 36 | 296 | 0.087 | 0.087 | 0.311 | True |
| 8 | 64 | 736 | 0.132 | 0.043 | 0.424 | True |
| 10 | 100 | 1,480 | 0.407 | 0.154 | 0.979 | True |
| 12 | 144 | 2,608 | 0.642 | 0.090 | 1.676 | True |
| 16 | 256 | 6,336 | 2.806 | 1.612 | 6.058 | True |
| 20 | 400 | 12,560 | 1.823 | 5.688 | 11.912 | True |
| 25 | 625 | 24,825 | 3.251 | 7.429 | 17.614 | True |
| 30 | 900 | 43,240 | 6.076 | 9.189 | 27.720 | True |
| 40 | 1,600 | 103,520 | 38.859 | 5.390 | 75.086 | True |
| 50 | 2,500 | 203,400 | 29.288 | 268.600 | 352.002 | True |
| 60 | 3,600 | 352,880 | 83.537 | 42.046 | 202.495 | True |

---

## 4. Requirement 3: Min-Conflicts & Proposed Variable-Selection Heuristic

### 4.1. Standard Min-Conflicts (Lecture 08)
- Assigns one queen per column (eliminating column conflicts by construction) and tracks row/diagonal occupancy counts in $O(1)$.
- At each step, selects a conflicted column **uniformly at random**, then moves its queen to a row that minimizes conflicts (random tie-breaking).

### 4.2. Proposed Heuristic: Max-Conflict with 1-Step Tabu (`MaxConflictMinConflictsSolver`)
- **Variable selection**: Instead of picking a conflicted column uniformly at random, select the conflicted column with the **maximum number of current conflicts** (breaking ties uniformly at random).
- **1-step tabu**: Exclude the column moved in the immediately preceding step whenever at least one other conflicted column exists, preventing 2-step oscillation cycles.
- **Rationale**: Repairing the most-conflicted queen removes the greatest number of constraint violations per step, accelerating convergence.

### 4.3. Experimental Comparison (20 paired trials per $N$, `max_steps=5000`)
Results saved in [`results/min_conflicts_results.csv`](results/min_conflicts_results.csv) and [`results/min_conflicts_comparison.png`](results/min_conflicts_comparison.png):

| $N$ | Standard Success | Proposed Success | Standard Avg Steps | Proposed Avg Steps | Step Reduction | Standard Avg Time (ms) | Proposed Avg Time (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 90.0% | 90.0% | 44.17 | 25.56 | 42.1% | 0.156 | 0.105 |
| 16 | 100.0% | 95.0% | 100.35 | 39.16 | 61.0% | 0.491 | 0.241 |
| 32 | 100.0% | 100.0% | 103.00 | 60.10 | 41.7% | 0.859 | 0.615 |
| 50 | 100.0% | 100.0% | 112.90 | 71.40 | 36.8% | 1.485 | 1.151 |
| 100 | 100.0% | 100.0% | 137.35 | 105.50 | 23.2% | 3.448 | 3.156 |
| 150 | 100.0% | 100.0% | 190.90 | 128.80 | 32.5% | 6.587 | 5.410 |
| 200 | 100.0% | 100.0% | 202.75 | 162.25 | 20.0% | 10.126 | 10.392 |

Step and runtime averages are calculated over successful trials; success rates are shown separately. The proposed heuristic reduced average steps in every tested configuration. It was faster for $N=8$ through $N=150$, and slightly slower at $N=200$ in this run.

---

## 5. How to Run

```bash
# Install dependencies (from Final_AI/)
pip install -r requirement.txt

# Run single-instance demo (default N=8)
python Task1/main.py --n 8

# Run full experiments and regenerate CSVs & plots
python Task1/main.py --experiment

# Run unit tests
python -m unittest discover -s Task1/tests -v
```
