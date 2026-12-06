"""Random Kakuro puzzle generator (solvable by construction)."""
from __future__ import annotations

import random
from typing import Dict, List

from models import KakuroPuzzle


def generate(rows: int, cols: int, density: float = 0.25, max_run: int = 7, seed: int = 0, name: str = "gen") -> KakuroPuzzle:
    rng = random.Random(seed)
    while True:
        white = [[(r > 0 and c > 0) and rng.random() > density for c in range(cols)] for r in range(rows)]
        # break runs longer than max_run, remove runs of length 1
        for _ in range(3):
            for r in range(rows):
                c = 0
                while c < cols:
                    if white[r][c]:
                        s = c
                        while c < cols and white[r][c]:
                            c += 1
                        if c - s > max_run:
                            white[r][s + rng.randint(2, max_run - 1) if max_run > 3 else s + 2] = False
                        elif c - s == 1:
                            white[r][s] = False
                    else:
                        c += 1
            for c in range(cols):
                r = 0
                while r < rows:
                    if white[r][c]:
                        s = r
                        while r < rows and white[r][c]:
                            r += 1
                        if r - s > max_run:
                            white[s + rng.randint(2, max_run - 1) if max_run > 3 else s + 2][c] = False
                        elif r - s == 1:
                            white[s][c] = False
                    else:
                        r += 1
        if sum(map(sum, white)) < rows * cols // 3:
            continue
        # fill with digits: randomized backtracking with all-different on runs
        cells = [(r, c) for r in range(rows) for c in range(cols) if white[r][c]]
        val: Dict = {}

        def ok(r: int, c: int, d: int) -> bool:
            rr = r - 1
            while rr >= 0 and white[rr][c]:
                if val.get((rr, c)) == d: return False
                rr -= 1
            cc = c - 1
            while cc >= 0 and white[r][cc]:
                if val.get((r, cc)) == d: return False
                cc -= 1
            return True

        def fill(i: int) -> bool:
            if i == len(cells):
                return True
            r, c = cells[i]
            ds = list(range(1, 10)); rng.shuffle(ds)
            for d in ds:
                if ok(r, c, d):
                    val[(r, c)] = d
                    if fill(i + 1): return True
                    del val[(r, c)]
            return False

        if not fill(0):
            continue
        # clue cells: every non-white cell that starts a run gets a clue; others are black
        grid: List[List[str]] = []
        for r in range(rows):
            row = []
            for c in range(cols):
                if white[r][c]:
                    row.append(".")
                    continue
                across = down = 0
                if c + 1 < cols and white[r][c + 1]:
                    cc = c + 1
                    while cc < cols and white[r][cc]:
                        across += val[(r, cc)]; cc += 1
                if r + 1 < rows and white[r + 1][c]:
                    rr = r + 1
                    while rr < rows and white[rr][c]:
                        down += val[(rr, c)]; rr += 1
                row.append(f"{down or ''}\\{across or ''}" if (down or across) else "#")
            grid.append(" ".join(row))
        return KakuroPuzzle.from_text("\n".join(grid), name=name)
