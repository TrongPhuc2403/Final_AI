"""Kakuro as a CSP: constraint propagation + backtracking search with Lecture-08 heuristics.

CSP model
  Variables   : every white cell.
  Domains     : {1..9}, stored as 9-bit masks (bit d-1 <-> digit d).
  Constraints : one per run - all-different AND sum == clue (a single n-ary constraint).

Propagation (`propagation`):
  'none' - only check constraints on full runs
  'fc'   - forward checking: after an assignment, prune the peers of that cell
  'ac'   - generalised arc consistency (GAC) on every run, to fixpoint (AC-3 style queue)
Variable ordering (`var_order`): 'static' | 'mrv' | 'mrv_degree'
Value ordering    (`value_order`): 'static' | 'lcv'
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Tuple

from models import Cell, KakuroPuzzle

FULL = 0b111111111
POP = [bin(i).count("1") for i in range(512)]


def bits(mask: int) -> List[int]:
    return [d for d in range(1, 10) if mask >> (d - 1) & 1]


@lru_cache(maxsize=None)
def combos(length: int, total: int) -> Tuple[int, ...]:
    """All digit sets (as masks) of `length` distinct digits 1..9 summing to `total`."""
    res: List[int] = []

    def rec(start: int, left: int, k: int, mask: int) -> None:
        if k == 0:
            if left == 0:
                res.append(mask)
            return
        for d in range(start, 10):
            if d > left:
                break
            rec(d + 1, left - d, k - 1, mask | 1 << (d - 1))

    rec(1, total, length, 0)
    return tuple(res)


@dataclass
class Stats:
    nodes: int = 0
    backtracks: int = 0
    prunings: int = 0          # number of domain values removed
    revisions: int = 0         # constraint (run) revisions
    time_ms: float = 0.0
    solved: bool = False
    max_depth: int = 0


class Recorder:
    """Records domain/assignment changes as events so the GUI can replay the search."""

    def __init__(self, limit: int = 300_000):
        self.events: List[tuple] = []
        self.limit = limit
        self.shown: Dict[Cell, Tuple[int, int]] = {}   # cell -> (domain, value)
        self.truncated = False

    def emit(self, dom: Dict[Cell, int], assign: Dict[Cell, int], note: str = "") -> None:
        if len(self.events) >= self.limit:
            self.truncated = True
            return
        changes = []
        for v, m in dom.items():
            state = (m, assign.get(v, 0))
            if self.shown.get(v) != state:
                self.shown[v] = state
                changes.append((v, state[0], state[1]))
        if changes or note:
            self.events.append((note, changes))


class KakuroSolver:
    def __init__(self, puzzle: KakuroPuzzle, propagation: str = "ac", var_order: str = "mrv_degree",
                 value_order: str = "lcv", seed: Optional[int] = None, recorder: Optional[Recorder] = None,
                 time_limit: Optional[float] = None):
        assert propagation in ("none", "fc", "ac")
        assert var_order in ("static", "mrv", "mrv_degree")
        assert value_order in ("static", "lcv")
        self.p = puzzle
        self.propagation, self.var_order, self.value_order = propagation, var_order, value_order
        self.vars = puzzle.variables
        self.runs = puzzle.runs
        self.cell_runs = puzzle.runs_of()
        self.rec = recorder
        self.rng = random.Random(seed)
        self.time_limit = time_limit
        self.stats = Stats()
        self._t0 = 0.0

    # ------------------------------------------------------------ propagation
    def _revise_run(self, ri: int, dom: Dict[Cell, int]) -> Optional[bool]:
        """Make run `ri` generalised-arc-consistent. Returns None on wipe-out, else True if pruned.

        Enumerates the digit sets (combos) for (len,sum) that can still be placed in the
        cells (via a small DFS over the cells), and keeps for each cell only digits that
        appear in some feasible assignment.
        """
        self.stats.revisions += 1
        run = self.runs[ri]
        cells = run.cells
        n = len(cells)
        doms = [dom[c] for c in cells]
        # cheap necessary filter by combos: digits must lie in the union of combos compatible with domains
        union = 0
        feasible = []
        for cm in combos(n, run.total):
            if all(doms[i] & cm for i in range(n)):
                feasible.append(cm)
                union |= cm
        if not feasible:
            return None
        support = [0] * n
        # exact support computation: DFS assigning distinct digits from feasible union
        order = sorted(range(n), key=lambda i: POP[doms[i] & union])
        assign = [0] * n

        def dfs(k: int, used: int, left: int) -> bool:
            if k == n:
                if left == 0:
                    for i in range(n):
                        support[i] |= 1 << (assign[i] - 1)
                    return True
                return False
            i = order[k]
            found = False
            avail = doms[i] & union & ~used
            rem = n - k - 1
            for d in bits(avail):
                if d > left:
                    break
                # bounds on remaining sum with `rem` distinct digits >= 1+2+..., cheap check
                if rem == 0 and d != left:
                    continue
                assign[i] = d
                if dfs(k + 1, used | 1 << (d - 1), left - d):
                    found = True
            return found

        if not dfs(0, 0, run.total):
            return None
        changed = False
        for i, c in enumerate(cells):
            new = doms[i] & support[i]
            if new != doms[i]:
                self.stats.prunings += POP[doms[i]] - POP[new]
                dom[c] = new
                changed = True
                if new == 0:
                    return None
        return changed

    def _propagate_ac(self, dom: Dict[Cell, int], queue: List[int]) -> bool:
        inq = set(queue)
        while queue:
            ri = queue.pop()
            inq.discard(ri)
            res = self._revise_run(ri, dom)
            if res is None:
                return False
            if res:
                for c in self.runs[ri].cells:
                    for rj in self.cell_runs[c]:
                        if rj != ri and rj not in inq:
                            queue.append(rj); inq.add(rj)
        return True

    def _forward_check(self, dom: Dict[Cell, int], assign: Dict[Cell, int], cell: Cell, val: int) -> bool:
        bit = 1 << (val - 1)
        for ri in self.cell_runs[cell]:
            run = self.runs[ri]
            left = run.total - sum(assign[c] for c in run.cells if c in assign)
            free = [c for c in run.cells if c not in assign]
            if not free:
                if left != 0:
                    return False
                continue
            for c in free:
                if dom[c] & bit:
                    dom[c] &= ~bit
                    self.stats.prunings += 1
                # bound pruning: digit d <= left - (min sum of the other free cells)
                k = len(free) - 1
                minrest = k * (k + 1) // 2
                maxrest = sum(range(9, 9 - k, -1)) if k else 0
                lo, hi = left - maxrest, left - minrest
                for d in range(1, 10):
                    if (d < lo or d > hi) and dom[c] >> (d - 1) & 1:
                        dom[c] &= ~(1 << (d - 1)); self.stats.prunings += 1
                if dom[c] == 0:
                    return False
        return True

    def _check_complete_runs(self, assign: Dict[Cell, int], cell: Cell) -> bool:
        for ri in self.cell_runs[cell]:
            run = self.runs[ri]
            vals = [assign[c] for c in run.cells if c in assign]
            if len(set(vals)) != len(vals):
                return False
            if len(vals) == len(run.cells) and sum(vals) != run.total:
                return False
            if sum(vals) > run.total:
                return False
        return True

    # ---------------------------------------------------------------- heuristics
    def _select_var(self, dom: Dict[Cell, int], assign: Dict[Cell, int]) -> Cell:
        unassigned = [v for v in self.vars if v not in assign]
        if self.var_order == "static":
            return unassigned[0]
        def degree(v: Cell) -> int:
            return sum(1 for ri in self.cell_runs[v] for c in self.runs[ri].cells if c not in assign and c != v)
        if self.var_order == "mrv":
            return min(unassigned, key=lambda v: POP[dom[v]])
        return min(unassigned, key=lambda v: (POP[dom[v]], -degree(v)))

    def _order_values(self, dom: Dict[Cell, int], assign: Dict[Cell, int], v: Cell) -> List[int]:
        vals = bits(dom[v])
        if self.value_order == "static":
            return vals
        def cost(d: int) -> int:   # number of peer domains containing d = options removed
            bit = 1 << (d - 1)
            return sum(1 for ri in self.cell_runs[v] for c in self.runs[ri].cells
                       if c != v and c not in assign and dom[c] & bit)
        return sorted(vals, key=cost)

    # -------------------------------------------------------------------- search
    def solve(self) -> Tuple[Optional[Dict[Cell, int]], Stats]:
        self._t0 = time.perf_counter()
        dom = {v: FULL for v in self.vars}
        ok = True
        if self.propagation == "ac":
            ok = self._propagate_ac(dom, list(range(len(self.runs))))
        elif self.propagation == "fc":
            # initial bounds pruning per run
            for run in self.runs:
                n = len(run.cells)
                lo = run.total - sum(range(9, 9 - (n - 1), -1)) if n > 1 else run.total
                hi = run.total - (n - 1) * n // 2
                for c in run.cells:
                    for d in range(1, 10):
                        if (d < lo or d > hi):
                            dom[c] &= ~(1 << (d - 1))
        if self.rec:
            self.rec.emit(dom, {}, "initial propagation")
        sol = self._search(dom, {}, 0) if ok and all(dom.values()) else None
        self.stats.time_ms = (time.perf_counter() - self._t0) * 1000
        self.stats.solved = sol is not None
        return sol, self.stats

    def _search(self, dom: Dict[Cell, int], assign: Dict[Cell, int], depth: int) -> Optional[Dict[Cell, int]]:
        if len(assign) == len(self.vars):
            return dict(assign)
        if self.time_limit and time.perf_counter() - self._t0 > self.time_limit:
            return None
        self.stats.max_depth = max(self.stats.max_depth, depth)
        v = self._select_var(dom, assign)
        for d in self._order_values(dom, assign, v):
            self.stats.nodes += 1
            new_dom = dict(dom)
            new_dom[v] = 1 << (d - 1)
            assign[v] = d
            if self.rec:
                self.rec.emit(new_dom, assign, f"assign {v}={d}")
            ok = self._check_complete_runs(assign, v)
            if ok and self.propagation == "ac":
                ok = self._propagate_ac(new_dom, [ri for ri in self.cell_runs[v]])
            elif ok and self.propagation == "fc":
                ok = self._forward_check(new_dom, assign, v, d)
            if ok:
                if self.rec:
                    self.rec.emit(new_dom, assign, "propagate")
                res = self._search(new_dom, assign, depth + 1)
                if res is not None:
                    return res
            del assign[v]
            self.stats.backtracks += 1
            if self.rec:
                self.rec.emit(dom, assign, f"backtrack {v}={d}")
        return None
