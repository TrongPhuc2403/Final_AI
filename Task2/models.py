from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

# Hướng di chuyển chuẩn trên lưới (dr, dc)
DIRECTIONS: Dict[str, Tuple[int, int]] = {
    'UP': (-1, 0),
    'DOWN': (1, 0),
    'LEFT': (0, -1),
    'RIGHT': (0, 1),
}

# 6 hành động theo đúng đặc tả đề bài
ALL_ACTIONS: Tuple[str, ...] = (
    'MOVE_UP',
    'MOVE_DOWN',
    'MOVE_LEFT',
    'MOVE_RIGHT',
    'FIRE',
    'STAY',
)

# Ký hiệu bản đồ: '#' tường biên, 'W' tường gạch (3 HP), '1'/'2' xe tăng (6 HP), 'A'/'Z' căn cứ (9 HP)
DEFAULT_MAP: Tuple[str, ...] = (
    "###########",
    "#A.W...W.2#",
    "#..W.W.W..#",
    "#W...#...W#",
    "#..W...W..#",
    "#W...#...W#",
    "#..W.W.W..#",
    "#1.W...W.Z#",
    "###########",
)

MAPS: Dict[str, Tuple[str, ...]] = {
    'arena': DEFAULT_MAP,
    'battle_city': (
        "###########",
        "#..W.A.W..#",
        "#1.W.W.W..#",
        "#..W...W..#",
        "#W.#...#.W#",
        "#..W...W..#",
        "#..W.W.W.2#",
        "#..W.Z.W..#",
        "###########",
    ),
    'duel': (
        "###########",
        "#A.......2#",
        "#..W...W..#",
        "#....#....#",
        "#..W...W..#",
        "#....#....#",
        "#..W...W..#",
        "#1.......Z#",
        "###########",
    ),
}

TANK_INIT_HP = 6
BASE_INIT_HP = 9
WALL_INIT_HP = 3
BULLET_SPEED = 3


@dataclass(frozen=True)
class TankInfo:
    pos: Tuple[int, int]
    facing: str
    hp: int


@dataclass(frozen=True)
class BaseInfo:
    pos: Tuple[int, int]
    hp: int


@dataclass(frozen=True)
class BulletInfo:
    pos: Tuple[int, int]
    direction: str
    owner: int


@dataclass(frozen=True)
class TankState:
    """Biểu diễn bất biến của một trạng thái trong Tank Battle (Zero-Sum Game)."""
    width: int
    height: int
    borders: FrozenSet[Tuple[int, int]]
    walls: Tuple[Tuple[Tuple[int, int], int], ...]
    tank1: TankInfo
    tank2: TankInfo
    base1: BaseInfo
    base2: BaseInfo
    bullets: Tuple[BulletInfo, ...]
    turn: int          # 1 (MAX) hoặc 2 (MIN)
    step_count: int
    max_steps: int

    def get_tank(self, player_id: int) -> TankInfo:
        return self.tank1 if player_id == 1 else self.tank2

    def get_opponent(self, player_id: int) -> TankInfo:
        return self.tank2 if player_id == 1 else self.tank1

    def get_base(self, player_id: int) -> BaseInfo:
        return self.base1 if player_id == 1 else self.base2

    def get_opponent_base(self, player_id: int) -> BaseInfo:
        return self.base2 if player_id == 1 else self.base1

    def wall_dict(self) -> Dict[Tuple[int, int], int]:
        return dict(self.walls)


class TankBattleEnv:
    """
    Mô hình hóa Tank Battle dưới dạng Zero-Sum Game theo đúng đặc tả:
    - Players: {1 (MAX), 2 (MIN)}
    - Actions: MOVE_UP, MOVE_DOWN, MOVE_LEFT, MOVE_RIGHT, FIRE, STAY
    - Entities: Tank (6 HP), Base (9 HP), Wall (3 HP), Damage = 1
    - Bullet: di chuyển 3 ô mỗi chu kỳ (xử lý va chạm từng ô một)
    - Terminal: Base hoặc Tank của một bên bị phá hủy (hp <= 0) hoặc đạt max_steps
    """

    WIN_UTILITY = 10000.0

    def __init__(self, map_lines: Optional[List[str]] = None, max_steps: int = 100):
        self.map_lines = list(map_lines) if map_lines is not None else list(DEFAULT_MAP)
        self.max_steps = max_steps
        self.initial_state = self._parse_map(self.map_lines)
        self.state = self.initial_state
        self.history: List[TankState] = []
        self.last_bullet_traces: List[Dict] = []

    def _parse_map(self, lines: List[str]) -> TankState:
        height = len(lines)
        width = max(len(line) for line in lines) if lines else 0
        borders: Set[Tuple[int, int]] = set()
        walls_list: List[Tuple[Tuple[int, int], int]] = []
        p1_pos = (height - 2, 1)
        p2_pos = (1, width - 2)
        b1_pos = (1, 1)
        b2_pos = (height - 2, width - 2)

        for r, line in enumerate(lines):
            for c, ch in enumerate(line):
                if ch == '#':
                    borders.add((r, c))
                elif ch == 'W':
                    walls_list.append(((r, c), WALL_INIT_HP))
                elif ch == '1':
                    p1_pos = (r, c)
                elif ch == '2':
                    p2_pos = (r, c)
                elif ch == 'A':
                    b1_pos = (r, c)
                elif ch == 'Z':
                    b2_pos = (r, c)

        walls_list.sort(key=lambda item: item[0])
        return TankState(
            width=width,
            height=height,
            borders=frozenset(borders),
            walls=tuple(walls_list),
            tank1=TankInfo(pos=p1_pos, facing='RIGHT', hp=TANK_INIT_HP),
            tank2=TankInfo(pos=p2_pos, facing='LEFT', hp=TANK_INIT_HP),
            base1=BaseInfo(pos=b1_pos, hp=BASE_INIT_HP),
            base2=BaseInfo(pos=b2_pos, hp=BASE_INIT_HP),
            bullets=(),
            turn=1,
            step_count=0,
            max_steps=self.max_steps,
        )

    def reset(self) -> TankState:
        self.state = self.initial_state
        self.history.clear()
        self.last_bullet_traces = []
        return self.state

    @staticmethod
    def is_terminal(state: TankState) -> bool:
        return (
            state.tank1.hp <= 0
            or state.base1.hp <= 0
            or state.tank2.hp <= 0
            or state.base2.hp <= 0
            or state.step_count >= state.max_steps
        )

    @classmethod
    def utility(cls, state: TankState) -> float:
        """Hàm lợi ích tính theo góc nhìn Player 1 (MAX)."""
        p1_dead = (state.tank1.hp <= 0 or state.base1.hp <= 0)
        p2_dead = (state.tank2.hp <= 0 or state.base2.hp <= 0)
        if p2_dead and not p1_dead:
            return cls.WIN_UTILITY - state.step_count * 0.5
        if p1_dead and not p2_dead:
            return -cls.WIN_UTILITY + state.step_count * 0.5
        if p1_dead and p2_dead:
            return 0.0
        hp_diff = (state.tank1.hp - state.tank2.hp) * 200.0 + (state.base1.hp - state.base2.hp) * 140.0
        return float(hp_diff)

    @staticmethod
    def trace_line_of_sight(state: TankState, shooter_id: int, direction: Optional[str] = None) -> Dict:
        """Kiểm tra tia ngắm thẳng từ xe tăng theo hướng chỉ định."""
        shooter = state.get_tank(shooter_id)
        opp_tank = state.get_opponent(shooter_id)
        opp_base = state.get_opponent_base(shooter_id)
        own_base = state.get_base(shooter_id)
        wmap = state.wall_dict()
        d = direction if direction is not None else shooter.facing
        dr, dc = DIRECTIONS[d]
        r, c = shooter.pos
        dist = 0

        while True:
            r += dr
            c += dc
            dist += 1
            if not (0 <= r < state.height and 0 <= c < state.width) or (r, c) in state.borders:
                return {'hit': 'border', 'pos': (r, c), 'dist': dist}
            pos = (r, c)
            if pos == opp_tank.pos:
                return {'hit': 'tank', 'pos': pos, 'dist': dist}
            if pos == opp_base.pos:
                return {'hit': 'opp_base', 'pos': pos, 'dist': dist}
            if pos == own_base.pos:
                return {'hit': 'own_base', 'pos': pos, 'dist': dist}
            if pos in wmap:
                return {'hit': 'wall', 'pos': pos, 'dist': dist, 'wall_hp': wmap[pos]}

    @staticmethod
    def get_legal_actions(state: TankState, player_id: Optional[int] = None) -> List[str]:
        """Trả về tập con hợp lệ từ đúng 6 hành động chuẩn."""
        if TankBattleEnv.is_terminal(state):
            return []
        pid = state.turn if player_id is None else player_id
        tank = state.get_tank(pid)
        opp = state.get_opponent(pid)
        wmap = state.wall_dict()
        blocked = state.borders | {state.base1.pos, state.base2.pos, opp.pos} | set(wmap.keys())

        actions: List[str] = []
        for d, (dr, dc) in DIRECTIONS.items():
            nr, nc = tank.pos[0] + dr, tank.pos[1] + dc
            if not (0 <= nr < state.height and 0 <= nc < state.width):
                continue
            # Không bao giờ bước hoặc xoay nòng úp mặt vào tường thép biên '#' vô ích
            if (nr, nc) in state.borders:
                continue
            can_step = (nr, nc) not in blocked
            if can_step or tank.facing != d:
                actions.append(f'MOVE_{d}')

        actions.append('FIRE')
        actions.append('STAY')
        return actions

    @staticmethod
    def _advance_owner_bullets(
        active_owner: int,
        bullets: List[BulletInfo],
        t1: TankInfo,
        t2: TankInfo,
        b1: BaseInfo,
        b2: BaseInfo,
        borders: FrozenSet[Tuple[int, int]],
        wmap: Dict[Tuple[int, int], int],
        width: int,
        height: int,
        traces_out: Optional[List[Dict]] = None,
    ) -> Tuple[List[BulletInfo], TankInfo, TankInfo, BaseInfo, BaseInfo]:
        """
        Di chuyển đạn của người chơi đang tới lượt tối đa BULLET_SPEED = 3 ô
        (đảm bảo mỗi viên đạn đi đúng 3 ô trong 1 chu kỳ 2 lượt chơi, kiểm tra va chạm từng ô).
        """
        hp_t1, hp_t2 = t1.hp, t2.hp
        hp_b1, hp_b2 = b1.hp, b2.hp
        surviving: List[BulletInfo] = []

        for b in bullets:
            if b.owner != active_owner:
                surviving.append(b)
                continue

            dr, dc = DIRECTIONS[b.direction]
            start_pos = b.pos
            r, c = b.pos
            hit_type = None

            for _ in range(BULLET_SPEED):
                r += dr
                c += dc
                if not (0 <= r < height and 0 <= c < width) or (r, c) in borders:
                    hit_type = 'border'
                    break
                pos = (r, c)
                if pos in wmap:
                    wmap[pos] -= 1
                    if wmap[pos] <= 0:
                        del wmap[pos]
                    hit_type = 'wall'
                    break
                if pos == t1.pos and b.owner != 1:
                    hp_t1 = max(0, hp_t1 - 1)
                    hit_type = 'tank'
                    break
                if pos == t2.pos and b.owner != 2:
                    hp_t2 = max(0, hp_t2 - 1)
                    hit_type = 'tank'
                    break
                if pos == b1.pos:
                    hp_b1 = max(0, hp_b1 - 1)
                    hit_type = 'base'
                    break
                if pos == b2.pos:
                    hp_b2 = max(0, hp_b2 - 1)
                    hit_type = 'base'
                    break

            if traces_out is not None:
                traces_out.append({
                    'start': start_pos,
                    'end': (r, c),
                    'owner': b.owner,
                    'hit': hit_type,
                })

            if hit_type is None:
                surviving.append(BulletInfo(pos=(r, c), direction=b.direction, owner=b.owner))

        return (
            surviving,
            TankInfo(pos=t1.pos, facing=t1.facing, hp=hp_t1),
            TankInfo(pos=t2.pos, facing=t2.facing, hp=hp_t2),
            BaseInfo(pos=b1.pos, hp=hp_b1),
            BaseInfo(pos=b2.pos, hp=hp_b2),
        )

    @staticmethod
    def apply_action(state: TankState, action: str, traces_out: Optional[List[Dict]] = None) -> TankState:
        """Hàm chuyển trạng thái đơn định T(s, a) -> s'."""
        pid = state.turn
        wmap = state.wall_dict()
        t1, t2 = state.tank1, state.tank2
        b1, b2 = state.base1, state.base2
        bullets_list = list(state.bullets)

        tank = t1 if pid == 1 else t2
        opp = t2 if pid == 1 else t1
        new_pos = tank.pos
        new_facing = tank.facing
        new_hp = tank.hp

        if action.startswith('MOVE_'):
            d = action.split('_')[1]
            dr, dc = DIRECTIONS[d]
            cand = (tank.pos[0] + dr, tank.pos[1] + dc)
            blocked = state.borders | {b1.pos, b2.pos, opp.pos} | set(wmap.keys())
            if 0 <= cand[0] < state.height and 0 <= cand[1] < state.width and cand not in blocked:
                new_pos = cand
                # Kiểm tra nếu xe bước trực tiếp vào viên đạn đối phương đang bay trên ô đó
                rem_bullets = []
                for b in bullets_list:
                    if b.pos == new_pos and b.owner != pid:
                        new_hp = max(0, new_hp - 1)
                    else:
                        rem_bullets.append(b)
                bullets_list = rem_bullets
            new_facing = d
        elif action == 'FIRE':
            bullets_list.append(BulletInfo(pos=tank.pos, direction=tank.facing, owner=pid))

        updated_tank = TankInfo(pos=new_pos, facing=new_facing, hp=new_hp)
        if pid == 1:
            t1 = updated_tank
        else:
            t2 = updated_tank

        bullets_list, t1, t2, b1, b2 = TankBattleEnv._advance_owner_bullets(
            pid, bullets_list, t1, t2, b1, b2, state.borders, wmap, state.width, state.height, traces_out
        )

        sorted_walls = tuple(sorted(wmap.items(), key=lambda item: item[0]))
        return TankState(
            width=state.width,
            height=state.height,
            borders=state.borders,
            walls=sorted_walls,
            tank1=t1,
            tank2=t2,
            base1=b1,
            base2=b2,
            bullets=tuple(bullets_list),
            turn=2 if pid == 1 else 1,
            step_count=state.step_count + 1,
            max_steps=state.max_steps,
        )

    def step(self, action: str) -> TankState:
        """Thực thi một nước đi trên môi trường hiện tại và lưu vết đường đạn cho GUI."""
        if self.is_terminal(self.state):
            return self.state
        self.history.append(self.state)
        traces: List[Dict] = []
        self.state = self.apply_action(self.state, action, traces_out=traces)
        self.last_bullet_traces = traces
        return self.state

    def undo(self) -> bool:
        if not self.history:
            return False
        self.state = self.history.pop()
        self.last_bullet_traces = []
        return True
