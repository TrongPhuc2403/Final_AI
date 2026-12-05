"""Kakuro data model: puzzle parsing, runs (sum constraints) and solution checking.

Text format (one row per line, tokens separated by spaces):
    #      black cell without clue
    .      white cell (to be filled with 1..9)
    D\\A   clue cell: D = sum of the run going DOWN, A = sum of the run going ACROSS
           either may be empty/0, e.g.  `16\\`  `\\7`  `16\\7`
Lines starting with `;` are comments.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Cell = Tuple[int, int]


@dataclass(frozen=True)
class Run:
    """One Kakuro constraint: the cells must hold distinct digits 1..9 summing to `total`."""
    total: int
    cells: Tuple[Cell, ...]
    direction: str  # 'across' or 'down'


@dataclass
class KakuroPuzzle:
    rows: int
    cols: int
    kind: List[List[str]]                     # 'B' black, 'C' clue, 'W' white
    clues: Dict[Cell, Tuple[int, int]]        # clue cell -> (down, across)
    runs: List[Run] = field(default_factory=list)
    name: str = "puzzle"

    # ------------------------------------------------------------------ parsing
    @classmethod
    def from_text(cls, text: str, name: str = "puzzle") -> "KakuroPuzzle":
        lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith(";")]
        grid = [l.split() for l in lines]
        rows, cols = len(grid), len(grid[0])
        if any(len(r) != cols for r in grid):
            raise ValueError("all rows must have the same number of tokens")
        kind = [["B"] * cols for _ in range(rows)]
        clues: Dict[Cell, Tuple[int, int]] = {}
        for r, row in enumerate(grid):
            for c, tok in enumerate(row):
                if tok == ".":
                    kind[r][c] = "W"
                elif tok == "#":
                    kind[r][c] = "B"
                elif "\\" in tok:
                    d, a = tok.split("\\")
                    kind[r][c] = "C"
                    clues[(r, c)] = (int(d or 0), int(a or 0))
                else:
                    raise ValueError(f"bad token {tok!r} at {(r, c)}")
        p = cls(rows, cols, kind, clues, name=name)
        p._build_runs()
        return p

    @classmethod
    def from_file(cls, path: str) -> "KakuroPuzzle":
        import os
        with open(path, encoding="utf-8") as f:
            return cls.from_text(f.read(), name=os.path.splitext(os.path.basename(path))[0])

    def to_text(self) -> str:
        out = []
        for r in range(self.rows):
            toks = []
            for c in range(self.cols):
                if self.kind[r][c] == "W":
                    toks.append(".")
                elif self.kind[r][c] == "C":
                    d, a = self.clues[(r, c)]
                    toks.append(f"{d or ''}\\{a or ''}")
                else:
                    toks.append("#")
            out.append(" ".join(toks))
        return "\n".join(out) + "\n"

    def _build_runs(self) -> None:
        self.runs = []
        for (r, c), (down, across) in sorted(self.clues.items()):
            if across:
                cells = []
                cc = c + 1
                while cc < self.cols and self.kind[r][cc] == "W":
                    cells.append((r, cc)); cc += 1
                if cells:
                    self.runs.append(Run(across, tuple(cells), "across"))
            if down:
                cells = []
                rr = r + 1
                while rr < self.rows and self.kind[rr][c] == "W":
                    cells.append((rr, c)); rr += 1
                if cells:
                    self.runs.append(Run(down, tuple(cells), "down"))

    # --------------------------------------------------------------- CSP view
    @property
    def variables(self) -> List[Cell]:
        return [(r, c) for r in range(self.rows) for c in range(self.cols) if self.kind[r][c] == "W"]

    def runs_of(self) -> Dict[Cell, List[int]]:
        """Map cell -> indices of runs containing it (each white cell is in up to 2 runs)."""
        m: Dict[Cell, List[int]] = {v: [] for v in self.variables}
        for i, run in enumerate(self.runs):
            for cell in run.cells:
                m[cell].append(i)
        return m

    def is_solution(self, assignment: Dict[Cell, int]) -> bool:
        if set(assignment) != set(self.variables):
            return False
        for run in self.runs:
            vals = [assignment[c] for c in run.cells]
            if len(set(vals)) != len(vals) or sum(vals) != run.total or not all(1 <= v <= 9 for v in vals):
                return False
        return True

    def format_solution(self, assignment: Optional[Dict[Cell, int]]) -> str:
        if assignment is None:
            return "(no solution)"
        out = []
        for r in range(self.rows):
            toks = []
            for c in range(self.cols):
                if self.kind[r][c] == "W":
                    toks.append(f"  {assignment.get((r, c), '.')}   ")
                elif self.kind[r][c] == "C":
                    d, a = self.clues[(r, c)]
                    toks.append(f"{d or '':>2}\\{a or '':<2} ")
                else:
                    toks.append(" #### ")
            out.append("".join(toks))
        return "\n".join(out)
