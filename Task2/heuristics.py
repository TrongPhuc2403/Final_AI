from collections import deque
from functools import lru_cache
from typing import FrozenSet, Tuple

from Task2.models import BULLET_SPEED, DIRECTIONS, TankBattleEnv, TankState


def basic_evaluation(state: TankState) -> float:
    """
    Hàm lượng giá cơ bản cho Minimax & Alpha-Beta tiêu chuẩn (đúng lý thuyết Lecture 07):
    chỉ sử dụng hàm lợi ích khách quan của trò chơi (thắng/thua hoặc chênh lệch máu thực thể),
    không sử dụng bất kỳ tri thức dẫn đường hay heuristic không gian nào.
    """
    return TankBattleEnv.utility(state)


@lru_cache(maxsize=4096)
def _cached_bfs_dist(
    width: int,
    height: int,
    borders: FrozenSet[Tuple[int, int]],
    wall_positions: Tuple[Tuple[int, int], ...],
    start: Tuple[int, int],
    goal: Tuple[int, int],
) -> int:
    """BFS tìm số bước ngắn nhất tránh tường (có lưu đệm lru_cache tăng tốc tìm kiếm sâu)."""
    if start == goal:
        return 0
    blocked = borders | set(wall_positions)
    visited = {start}
    q = deque([(start[0], start[1], 0)])

    while q:
        r, c, d = q.popleft()
        for dr, dc in DIRECTIONS.values():
            nr, nc = r + dr, c + dc
            npos = (nr, nc)
            if npos == goal:
                return d + 1
            if 0 <= nr < height and 0 <= nc < width and npos not in blocked and npos not in visited:
                visited.add(npos)
                q.append((nr, nc, d + 1))

    return abs(start[0] - goal[0]) + abs(start[1] - goal[1]) + 12


def tactical_heuristic(state: TankState) -> float:
    """
    Hàm Heuristic chiến thuật chuyên sâu cho Heuristic Minimax & Heuristic Alpha-Beta:
    1. Tỷ trọng sinh tồn Tank (240đ/HP, 6 HP) cao hơn Base (140đ/HP, 9 HP).
    2. Quyền chủ động lượt bắn (state.turn) và phạt nặng khi đứng phơi mình trước họng pháo địch.
    3. Quét đường bay thực tế của mọi viên đạn trên bản đồ (xét chắn tường) để né đạn từ xa.
    4. Dẫn đường bằng BFS vượt chướng ngại vật tới căn cứ và xe tăng đối phương.
    """
    if TankBattleEnv.is_terminal(state):
        return TankBattleEnv.utility(state)

    t1, t2 = state.tank1, state.tank2
    b1, b2 = state.base1, state.base2
    wmap = state.wall_dict()

    # 1. Chênh lệch máu thực thể (ưu tiên bảo toàn và tiêu diệt Tank 6 HP trước Base 9 HP)
    score = (t1.hp - t2.hp) * 240.0 + (b1.hp - b2.hp) * 140.0
    if t1.hp <= 2 and t2.hp > t1.hp:
        score -= 55.0
    elif t2.hp <= 2 and t1.hp > t2.hp:
        score += 55.0

    # 2. Đánh giá đường ngắm và quyền chủ động nổ súng theo lượt (state.turn)
    los1 = TankBattleEnv.trace_line_of_sight(state, 1)
    los2 = TankBattleEnv.trace_line_of_sight(state, 2)

    if los1['hit'] == 'tank':
        if los1['dist'] <= BULLET_SPEED:
            score += 155.0 if state.turn == 1 else 60.0
        else:
            score += 75.0 if los2['hit'] != 'tank' else 35.0
    elif los1['hit'] == 'opp_base':
        score += (90.0 if state.turn == 1 else 40.0) if los1['dist'] <= BULLET_SPEED else 22.0
    elif los1['hit'] == 'wall' and los1['dist'] <= BULLET_SPEED:
        score += 5.0

    if los2['hit'] == 'tank':
        if los2['dist'] <= BULLET_SPEED:
            score -= 155.0 if state.turn == 2 else 60.0
        else:
            score -= 75.0 if los1['hit'] != 'tank' else 35.0
    elif los2['hit'] == 'opp_base':
        score -= (90.0 if state.turn == 2 else 40.0) if los2['dist'] <= BULLET_SPEED else 22.0
    elif los2['hit'] == 'wall' and los2['dist'] <= BULLET_SPEED:
        score -= 5.0

    # 3. Quét đường bay thực tế của các viên đạn đang có trên sân (dừng nếu có tường cản)
    for b in state.bullets:
        dr, dc = DIRECTIONS[b.direction]
        r, c = b.pos
        for step in range(1, BULLET_SPEED * 2 + 1):
            r += dr
            c += dc
            if not (0 <= r < state.height and 0 <= c < state.width) or (r, c) in state.borders or (r, c) in wmap:
                break
            urgency = 185.0 if step <= BULLET_SPEED else 95.0
            if (r, c) == t1.pos and b.owner != 1:
                score -= urgency
                break
            if (r, c) == t2.pos and b.owner != 2:
                score += urgency
                break
            if (r, c) == b1.pos:
                score -= 70.0
                break
            if (r, c) == b2.pos:
                score += 70.0
                break

    # 4. Dẫn đường BFS vượt tường tới Base địch
    wall_coords = tuple(pos for pos, _ in state.walls)
    p1_to_b2 = _cached_bfs_dist(state.width, state.height, state.borders, wall_coords, t1.pos, b2.pos)
    p2_to_b1 = _cached_bfs_dist(state.width, state.height, state.borders, wall_coords, t2.pos, b1.pos)
    score += (p2_to_b1 - p1_to_b2) * 7.0

    return score
