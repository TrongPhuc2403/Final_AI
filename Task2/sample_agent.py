"""
File mẫu minh họa chuẩn giao tiếp để tích hợp thuật toán của nhóm khác vào môi trường Tank Battle.
Chỉ cần định nghĩa biến NAME (tùy chọn) và hàm get_action(state, player_id).
"""

from Task2.models import DIRECTIONS, TankBattleEnv, TankState

NAME = "Greedy External"


def get_action(state: TankState, player_id: int) -> str:
    legal = TankBattleEnv.get_legal_actions(state, player_id)
    if not legal:
        return 'STAY'

    tank = state.get_tank(player_id)
    opp_base = state.get_opponent_base(player_id)

    trace = TankBattleEnv.trace_line_of_sight(state, player_id)
    if trace['hit'] in ('tank', 'opp_base', 'wall') and 'FIRE' in legal:
        return 'FIRE'

    best_act = legal[0]
    best_dist = 10**9
    for act in legal:
        if act.startswith('MOVE_'):
            d = act.split('_')[1]
            dr, dc = DIRECTIONS[d]
            nr, nc = tank.pos[0] + dr, tank.pos[1] + dc
            dist = abs(nr - opp_base.pos[0]) + abs(nc - opp_base.pos[1])
            if dist < best_dist:
                best_dist = dist
                best_act = act
    return best_act
