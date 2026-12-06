import math
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from Task2.heuristics import basic_evaluation, tactical_heuristic
from Task2.models import DIRECTIONS, TankBattleEnv, TankState


@dataclass
class SearchStats:
    action: str
    value: float
    explored_states: int
    pruned_branches: int
    max_depth_reached: int
    time_ms: float


class BaseAdversarialAgent(ABC):
    """
    Lớp cơ sở cho 4 cấu hình thuật toán tìm kiếm đối kháng (Lecture 07):
    - Đảm bảo giá trị Minimax / Alpha-Beta thuần khiết toán học (không cộng/trừ phạt giả vào giá trị nút).
    - Lịch sử ô vừa đi chỉ dùng để ưu tiên thứ tự xét nhánh ở nút gốc khi các nước đi có giá trị bằng nhau,
      giúp xe tăng tự động tuần tra thay vì dao động lặp lại 2 ô mà vẫn giữ nguyên 100% giá trị Minimax.
    """

    def __init__(self, name: str, max_depth: int = 3, eval_fn: Optional[Callable[[TankState], float]] = None):
        self.name = name
        self.max_depth = max(1, int(max_depth))
        self.eval_fn = eval_fn if eval_fn is not None else basic_evaluation
        self.explored_states = 0
        self.pruned_branches = 0
        self.max_depth_reached = 0
        self.recent_positions: List[Tuple[int, int]] = []

    def reset(self):
        self.recent_positions.clear()

    def choose_action(self, state: TankState) -> SearchStats:
        self.explored_states = 0
        self.pruned_branches = 0
        self.max_depth_reached = 0

        t0 = time.perf_counter()
        action, value = self._search_root(state)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        nxt = TankBattleEnv.apply_action(state, action)
        new_pos = nxt.get_tank(state.turn).pos
        self.recent_positions.append(new_pos)
        if len(self.recent_positions) > 12:
            self.recent_positions.pop(0)

        return SearchStats(
            action=action,
            value=value,
            explored_states=self.explored_states,
            pruned_branches=self.pruned_branches,
            max_depth_reached=self.max_depth_reached,
            time_ms=elapsed_ms,
        )

    def get_action(self, state: TankState, player_id: Optional[int] = None) -> str:
        return self.choose_action(state).action

    def _root_ordered_actions(self, state: TankState) -> List[str]:
        """
        Sắp xếp thứ tự duyệt ở nút gốc: ưu tiên ô chưa đi gần đây để tránh lặp 2 ô khi hòa điểm,
        nhưng tuyệt đối không thay đổi hàm lượng giá nên Minimax và Alpha-Beta luôn đồng nhất giá trị.
        """
        actions = self._order_actions(state, TankBattleEnv.get_legal_actions(state))
        if not self.recent_positions:
            return actions

        pid = state.turn
        cur_pos = state.get_tank(pid).pos

        def visit_rank(act: str) -> Tuple[int, int]:
            if act.startswith('MOVE_'):
                d = act.split('_')[1]
                dr, dc = DIRECTIONS[d]
                cand = (cur_pos[0] + dr, cur_pos[1] + dc)
                nxt = TankBattleEnv.apply_action(state, act)
                actual_pos = nxt.get_tank(pid).pos
                # Nếu đâm vào tường chỉ xoay nòng tại chỗ thì xếp sau bước di chuyển sang ô mới
                stayed = 1 if actual_pos == cur_pos else 0
                return (self.recent_positions.count(actual_pos), stayed)
            if act == 'FIRE':
                # Nếu đường đạn bắn trúng mục tiêu thì giữ ưu tiên cao, ngược lại tránh bắn khống liên tục
                tr = TankBattleEnv.trace_line_of_sight(state, pid)
                if tr['hit'] in ('tank', 'opp_base', 'wall'):
                    return (0, 0)
                return (self.recent_positions.count(cur_pos) + 1, 1)
            return (self.recent_positions.count(cur_pos) + 2, 2)

        return sorted(actions, key=visit_rank)

    def _order_actions(self, state: TankState, actions: List[str]) -> List[str]:
        return actions

    @abstractmethod
    def _search_root(self, state: TankState) -> Tuple[str, float]:
        pass


class MinimaxAgent(BaseAdversarialAgent):
    """Cấu hình 1: Minimax Search chuẩn (Lecture 07) sử dụng hàm utility cơ bản."""

    def __init__(self, max_depth: int = 3):
        super().__init__(name="Minimax", max_depth=max_depth, eval_fn=basic_evaluation)

    def _search_root(self, state: TankState) -> Tuple[str, float]:
        actions = self._root_ordered_actions(state)
        if not actions:
            return 'STAY', self.eval_fn(state)

        maximizing = (state.turn == 1)
        best_action = actions[0]
        best_val = -math.inf if maximizing else math.inf

        for act in actions:
            nxt = TankBattleEnv.apply_action(state, act)
            val = self._minimax(nxt, self.max_depth - 1, 1)
            if maximizing:
                if val > best_val:
                    best_val = val
                    best_action = act
            else:
                if val < best_val:
                    best_val = val
                    best_action = act
        return best_action, best_val

    def _minimax(self, state: TankState, depth_left: int, current_depth: int) -> float:
        self.explored_states += 1
        if current_depth > self.max_depth_reached:
            self.max_depth_reached = current_depth

        if depth_left == 0 or TankBattleEnv.is_terminal(state):
            return self.eval_fn(state)

        actions = TankBattleEnv.get_legal_actions(state)
        if state.turn == 1:
            best = -math.inf
            for act in actions:
                val = self._minimax(TankBattleEnv.apply_action(state, act), depth_left - 1, current_depth + 1)
                if val > best:
                    best = val
            return best
        else:
            best = math.inf
            for act in actions:
                val = self._minimax(TankBattleEnv.apply_action(state, act), depth_left - 1, current_depth + 1)
                if val < best:
                    best = val
            return best


class AlphaBetaAgent(BaseAdversarialAgent):
    """Cấu hình 2: Alpha-Beta Search chuẩn (Lecture 07) sử dụng hàm utility cơ bản."""

    def __init__(self, max_depth: int = 3):
        super().__init__(name="Alpha-Beta", max_depth=max_depth, eval_fn=basic_evaluation)

    def _search_root(self, state: TankState) -> Tuple[str, float]:
        actions = self._root_ordered_actions(state)
        if not actions:
            return 'STAY', self.eval_fn(state)

        maximizing = (state.turn == 1)
        alpha = -math.inf
        beta = math.inf
        best_action = actions[0]
        best_val = -math.inf if maximizing else math.inf

        for act in actions:
            nxt = TankBattleEnv.apply_action(state, act)
            val = self._alphabeta(nxt, self.max_depth - 1, 1, alpha, beta)
            if maximizing:
                if val > best_val:
                    best_val = val
                    best_action = act
                alpha = max(alpha, best_val)
            else:
                if val < best_val:
                    best_val = val
                    best_action = act
                beta = min(beta, best_val)
        return best_action, best_val

    def _alphabeta(self, state: TankState, depth_left: int, current_depth: int, alpha: float, beta: float) -> float:
        self.explored_states += 1
        if current_depth > self.max_depth_reached:
            self.max_depth_reached = current_depth

        if depth_left == 0 or TankBattleEnv.is_terminal(state):
            return self.eval_fn(state)

        actions = self._order_actions(state, TankBattleEnv.get_legal_actions(state))
        if state.turn == 1:
            value = -math.inf
            for i, act in enumerate(actions):
                value = max(value, self._alphabeta(TankBattleEnv.apply_action(state, act), depth_left - 1, current_depth + 1, alpha, beta))
                alpha = max(alpha, value)
                if alpha >= beta:
                    self.pruned_branches += len(actions) - i - 1
                    break
            return value
        else:
            value = math.inf
            for i, act in enumerate(actions):
                value = min(value, self._alphabeta(TankBattleEnv.apply_action(state, act), depth_left - 1, current_depth + 1, alpha, beta))
                beta = min(beta, value)
                if alpha >= beta:
                    self.pruned_branches += len(actions) - i - 1
                    break
            return value


class HeuristicMinimaxAgent(MinimaxAgent):
    """Cấu hình 3: Heuristic Minimax Search (H-Minimax - thay UTILITY bằng EVAL tại cutoff)."""

    def __init__(self, max_depth: int = 3):
        BaseAdversarialAgent.__init__(
            self,
            name="Heuristic Minimax",
            max_depth=max_depth,
            eval_fn=tactical_heuristic,
        )


class HeuristicAlphaBetaAgent(AlphaBetaAgent):
    """Cấu hình 4: Heuristic Minimax kết hợp Alpha-Beta Pruning và Move Ordering."""

    def __init__(self, max_depth: int = 3):
        BaseAdversarialAgent.__init__(
            self,
            name="Heuristic Alpha-Beta",
            max_depth=max_depth,
            eval_fn=tactical_heuristic,
        )

    def _order_actions(self, state: TankState, actions: List[str]) -> List[str]:
        """Sắp xếp nước đi tiềm năng lên trước để tối đa hóa số nhánh cắt tỉa Alpha-Beta."""
        pid = state.turn
        tank = state.get_tank(pid)
        opp = state.get_opponent(pid)
        opp_base = state.get_opponent_base(pid)

        def priority(act: str) -> int:
            if act == 'FIRE':
                trace = TankBattleEnv.trace_line_of_sight(state, pid)
                if trace['hit'] in ('tank', 'opp_base'):
                    return 0
                if trace['hit'] == 'wall':
                    return 3
                return 5
            if act.startswith('MOVE_'):
                d = act.split('_')[1]
                dr, dc = DIRECTIONS[d]
                nr, nc = tank.pos[0] + dr, tank.pos[1] + dc
                cur_dist = min(
                    abs(tank.pos[0] - opp.pos[0]) + abs(tank.pos[1] - opp.pos[1]),
                    abs(tank.pos[0] - opp_base.pos[0]) + abs(tank.pos[1] - opp_base.pos[1]),
                )
                new_dist = min(
                    abs(nr - opp.pos[0]) + abs(nc - opp.pos[1]),
                    abs(nr - opp_base.pos[0]) + abs(nc - opp_base.pos[1]),
                )
                if nr == opp.pos[0] or nc == opp.pos[1] or nr == opp_base.pos[0] or nc == opp_base.pos[1]:
                    return 1
                return 2 if new_dist < cur_dist else 4
            return 6

        return sorted(actions, key=priority)


AGENT_REGISTRY = {
    'minimax': MinimaxAgent,
    'alphabeta': AlphaBetaAgent,
    'heuristic_minimax': HeuristicMinimaxAgent,
    'heuristic_alphabeta': HeuristicAlphaBetaAgent,
}
