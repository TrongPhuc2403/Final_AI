import math
import os
import random
import sys
from typing import Dict, List, Optional, Tuple

import pygame

from Task2.agent_loader import load_agent
from Task2.models import (
    BASE_INIT_HP,
    DIRECTIONS,
    MAPS,
    TANK_INIT_HP,
    WALL_INIT_HP,
    TankBattleEnv,
    TankState,
)
from Task2.search import BaseAdversarialAgent


ALGO_CHOICES = [
    ('minimax', 'Minimax'),
    ('alphabeta', 'Alpha-Beta'),
    ('heuristic_minimax', 'H-Minimax'),
    ('heuristic_alphabeta', 'H-AlphaBeta'),
]


class TankBattleGUI:
    """Giao diện PyGame chuyên nghiệp cho Tank Battle (AI vs AI hoặc Human vs AI)."""

    def __init__(
        self,
        p1_id: str = 'heuristic_alphabeta',
        p2_id: str = 'minimax',
        depth: int = 3,
        max_steps: int = 100,
        human_p1: bool = False,
        map_name: str = 'arena',
    ):
        pygame.init()
        pygame.display.set_caption("Tank Battle Arena - Adversarial Search")

        self.map_name = map_name if map_name in MAPS else 'arena'
        self.env = TankBattleEnv(map_lines=list(MAPS[self.map_name]), max_steps=max_steps)
        self.depth = max(1, min(5, int(depth)))
        self.p1_id = p1_id
        self.p2_id = p2_id
        self.human_p1 = human_p1

        self.agent1: BaseAdversarialAgent = load_agent(p1_id, max_depth=self.depth)
        self.agent2: BaseAdversarialAgent = load_agent(p2_id, max_depth=self.depth)

        self.tile_size = 58
        self.sidebar_width = 365
        self.header_h = 52
        self.grid_w = self.env.state.width * self.tile_size
        self.grid_h = self.env.state.height * self.tile_size

        self.screen_w = self.grid_w + self.sidebar_width + 44
        self.screen_h = max(650, self.grid_h + self.header_h + 36)
        self.screen = pygame.display.set_mode((self.screen_w, self.screen_h))
        self.clock = pygame.time.Clock()

        font_names = ['segoeui', 'tahoma', 'verdana', 'arial', 'helvetica']
        try:
            self.font_title = pygame.font.SysFont(font_names, 19, bold=True)
            self.font_large = pygame.font.SysFont(font_names, 15, bold=True)
            self.font_medium = pygame.font.SysFont(font_names, 13, bold=True)
            self.font_regular = pygame.font.SysFont(font_names, 13)
            self.font_small = pygame.font.SysFont(font_names, 11)
        except Exception:
            self.font_title = pygame.font.Font(None, 24)
            self.font_large = pygame.font.Font(None, 20)
            self.font_medium = pygame.font.Font(None, 18)
            self.font_regular = pygame.font.Font(None, 17)
            self.font_small = pygame.font.Font(None, 14)

        self.color_bg = (13, 17, 24)
        self.color_panel = (22, 27, 38)
        self.color_card = (30, 36, 50)
        self.color_border = (52, 62, 84)
        self.color_accent = (245, 198, 28)
        self.color_text = (240, 244, 252)
        self.color_muted = (152, 164, 188)
        self.color_p1 = (56, 165, 248)
        self.color_p2 = (244, 88, 86)

        self.is_paused = True
        self.speed_options = [('1x', 340), ('2x', 170), ('4x', 75)]
        self.speed_idx = 0
        self.step_delay = self.speed_options[0][1]
        self.last_step_time = 0
        self.human_ai_wait_since = 0

        self.anim_start = 0
        self.anim_duration = 190
        self.p1_from = self.env.state.tank1.pos
        self.p2_from = self.env.state.tank2.pos
        self.active_traces: List[Dict] = []
        self.particles: List[Dict] = []
        self.scorch_marks: List[Tuple[int, int]] = []
        self.rng = random.Random(42)

        self.stats1 = {'act': 'READY', 'nodes': 0, 'pruned': 0, 'ms': 0.0}
        self.stats2 = {'act': 'READY', 'nodes': 0, 'pruned': 0, 'ms': 0.0}
        self.ui_rects: Dict[str, pygame.Rect] = {}

    def _reload_agents(self):
        self.agent1 = load_agent(self.p1_id, max_depth=self.depth)
        self.agent2 = load_agent(self.p2_id, max_depth=self.depth)

    def _get_anim_progress(self) -> float:
        if self.anim_start == 0:
            return 1.0
        elapsed = pygame.time.get_ticks() - self.anim_start
        if elapsed >= self.anim_duration:
            return 1.0
        t = max(0.0, elapsed / float(self.anim_duration))
        return 1.0 - (1.0 - t) * (1.0 - t)

    def _spawn_explosion(self, grid_pos: Tuple[int, int], color: Tuple[int, int, int], count: int = 16):
        ox, oy = 18, self.header_h + 14
        cx = ox + grid_pos[1] * self.tile_size + self.tile_size // 2
        cy = oy + grid_pos[0] * self.tile_size + self.tile_size // 2
        for _ in range(count):
            ang = self.rng.uniform(0, 2 * math.pi)
            spd = self.rng.uniform(1.2, 4.2)
            self.particles.append({
                'x': float(cx),
                'y': float(cy),
                'vx': math.cos(ang) * spd,
                'vy': math.sin(ang) * spd,
                'life': self.rng.randint(14, 24),
                'size': self.rng.randint(2, 5),
                'color': color,
            })

    def _record_transition(self, prev_state: TankState):
        self.p1_from = prev_state.tank1.pos
        self.p2_from = prev_state.tank2.pos
        self.anim_start = pygame.time.get_ticks()
        self.active_traces = [
            {**tr, 't0': self.anim_start}
            for tr in getattr(self.env, 'last_bullet_traces', [])
        ]

        curr = self.env.state
        prev_w = prev_state.wall_dict()
        curr_w = curr.wall_dict()
        for wpos, old_hp in prev_w.items():
            if wpos not in curr_w:
                self.scorch_marks.append(wpos)
                self._spawn_explosion(wpos, (235, 130, 65), count=18)
            elif curr_w[wpos] < old_hp:
                self._spawn_explosion(wpos, (220, 150, 80), count=8)

        if curr.tank1.hp < prev_state.tank1.hp:
            self._spawn_explosion(curr.tank1.pos, (255, 200, 70), count=22)
        if curr.tank2.hp < prev_state.tank2.hp:
            self._spawn_explosion(curr.tank2.pos, (255, 200, 70), count=22)
        if curr.base1.hp < prev_state.base1.hp:
            self._spawn_explosion(curr.base1.pos, (120, 200, 255), count=20)
        if curr.base2.hp < prev_state.base2.hp:
            self._spawn_explosion(curr.base2.pos, (255, 120, 120), count=20)

    def step_ai_turn(self):
        if TankBattleEnv.is_terminal(self.env.state):
            self.is_paused = True
            return

        pid = self.env.state.turn
        if pid == 1 and self.human_p1:
            return

        prev = self.env.state
        agent = self.agent1 if pid == 1 else self.agent2
        res = agent.choose_action(prev)
        self.env.step(res.action)
        self._record_transition(prev)

        info = {
            'act': res.action,
            'nodes': res.explored_states,
            'pruned': res.pruned_branches,
            'ms': round(res.time_ms, 2),
        }
        if pid == 1:
            self.stats1 = info
        else:
            self.stats2 = info

    def step_human_action(self, action: str):
        if TankBattleEnv.is_terminal(self.env.state):
            return
        if self.env.state.turn != 1 or not self.human_p1:
            return
        legal = TankBattleEnv.get_legal_actions(self.env.state, 1)
        if action not in legal:
            return
        prev = self.env.state
        self.env.step(action)
        self._record_transition(prev)
        self.stats1 = {'act': action, 'nodes': 1, 'pruned': 0, 'ms': 0.0}
        self.human_ai_wait_since = pygame.time.get_ticks()

    def undo_turn(self):
        prev = self.env.state
        if self.env.undo():
            self.p1_from = prev.tank1.pos
            self.p2_from = prev.tank2.pos
            self.anim_start = pygame.time.get_ticks()
            if self.scorch_marks and len(self.env.state.walls) > len(prev.walls):
                self.scorch_marks.pop()

    def _switch_map(self, map_name: str):
        if map_name not in MAPS:
            return
        self.map_name = map_name
        self.env = TankBattleEnv(map_lines=list(MAPS[map_name]), max_steps=self.env.max_steps)
        self.reset_game()

    def reset_game(self):
        self.env.reset()
        if hasattr(self.agent1, 'reset'):
            self.agent1.reset()
        if hasattr(self.agent2, 'reset'):
            self.agent2.reset()
        self.p1_from = self.env.state.tank1.pos
        self.p2_from = self.env.state.tank2.pos
        self.anim_start = 0
        self.active_traces.clear()
        self.particles.clear()
        self.scorch_marks.clear()
        self.is_paused = True
        self.stats1 = {'act': 'READY', 'nodes': 0, 'pruned': 0, 'ms': 0.0}
        self.stats2 = {'act': 'READY', 'nodes': 0, 'pruned': 0, 'ms': 0.0}

    def draw_header(self):
        hdr = pygame.Rect(18, 12, self.screen_w - 36, self.header_h - 14)
        pygame.draw.rect(self.screen, self.color_panel, hdr, border_radius=10)
        pygame.draw.rect(self.screen, self.color_border, hdr, width=1, border_radius=10)

        title = self.font_title.render("TANK BATTLE ARENA", True, self.color_accent)
        sub = self.font_small.render("Adversarial Search | Tank (6 HP) | Base (9 HP) | Wall (3 HP) | Bullet 3 o/luot", True, self.color_muted)
        self.screen.blit(title, (hdr.x + 14, hdr.y + 4))
        self.screen.blit(sub, (hdr.x + 14, hdr.y + 23))

        st = self.env.state
        turn_col = self.color_p1 if st.turn == 1 else self.color_p2
        turn_badge = pygame.Rect(hdr.right - 255, hdr.y + 6, 122, 26)
        pygame.draw.rect(self.screen, (18, 22, 32), turn_badge, border_radius=6)
        pygame.draw.rect(self.screen, turn_col, turn_badge, width=1, border_radius=6)
        t_lbl = self.font_medium.render(f"Lượt: P{st.turn} ({'MAX' if st.turn == 1 else 'MIN'})", True, turn_col)
        self.screen.blit(t_lbl, (turn_badge.centerx - t_lbl.get_width() // 2, turn_badge.centery - t_lbl.get_height() // 2))

        step_badge = pygame.Rect(hdr.right - 123, hdr.y + 6, 110, 26)
        pygame.draw.rect(self.screen, (18, 22, 32), step_badge, border_radius=6)
        pygame.draw.rect(self.screen, self.color_border, step_badge, width=1, border_radius=6)
        s_lbl = self.font_medium.render(f"Bước {st.step_count}/{st.max_steps}", True, self.color_text)
        self.screen.blit(s_lbl, (step_badge.centerx - s_lbl.get_width() // 2, step_badge.centery - s_lbl.get_height() // 2))

    def _draw_steel_wall(self, rect: pygame.Rect):
        pygame.draw.rect(self.screen, (52, 60, 74), rect)
        inner = rect.inflate(-6, -6)
        pygame.draw.rect(self.screen, (88, 100, 120), inner, border_radius=5)
        pygame.draw.line(self.screen, (145, 158, 182), (inner.left + 3, inner.top + 2), (inner.right - 3, inner.top + 2), 2)
        pygame.draw.line(self.screen, (42, 48, 60), (inner.left + 3, inner.bottom - 2), (inner.right - 3, inner.bottom - 2), 2)
        pygame.draw.line(self.screen, (72, 82, 100), (inner.left + 7, inner.top + 7), (inner.right - 7, inner.bottom - 7), 2)
        pygame.draw.line(self.screen, (72, 82, 100), (inner.left + 7, inner.bottom - 7), (inner.right - 7, inner.top + 7), 2)
        pygame.draw.rect(self.screen, (34, 40, 50), rect, width=1)

    def _draw_destructible_wall(self, rect: pygame.Rect, hp: int):
        pygame.draw.rect(self.screen, (72, 40, 32), rect)
        pad = 2
        row_h = (rect.height - pad * 3) // 2
        y1 = rect.top + pad
        w1 = (rect.width - pad * 3) // 2

        # Màu gạch tối dần khi bị mất máu
        tone = 1.0 if hp == 3 else (0.78 if hp == 2 else 0.56)
        c1 = (int(166 * tone), int(94 * tone), int(68 * tone))
        c2 = (int(138 * tone), int(76 * tone), int(54 * tone))

        for b in (
            pygame.Rect(rect.left + pad, y1, w1, row_h),
            pygame.Rect(rect.left + pad * 2 + w1, y1, rect.width - w1 - pad * 3, row_h),
        ):
            pygame.draw.rect(self.screen, c1, b, border_radius=3)

        y2 = y1 + row_h + pad
        qw = rect.width // 4
        for b in (
            pygame.Rect(rect.left + pad, y2, qw - pad, row_h),
            pygame.Rect(rect.left + qw + pad, y2, qw * 2 - pad, row_h),
            pygame.Rect(rect.left + qw * 3 + pad, y2, rect.width - qw * 3 - pad * 2, row_h),
        ):
            pygame.draw.rect(self.screen, c2, b, border_radius=3)

        # Vết nứt khi tường bị hư hại
        if hp < WALL_INIT_HP:
            pygame.draw.lines(
                self.screen, (30, 18, 14), False,
                [(rect.left + 8, rect.top + 8), (rect.centerx, rect.centery), (rect.right - 10, rect.bottom - 8)], 2
            )
        if hp == 1:
            pygame.draw.lines(
                self.screen, (30, 18, 14), False,
                [(rect.right - 10, rect.top + 10), (rect.centerx - 4, rect.centery + 2), (rect.left + 10, rect.bottom - 10)], 2
            )

        # Chấm chỉ báo HP tường (1-3)
        for i in range(WALL_INIT_HP):
            col = (245, 198, 28) if i < hp else (45, 28, 24)
            pygame.draw.circle(self.screen, col, (rect.centerx - 8 + i * 8, rect.bottom - 6), 2)

    def _draw_base(self, rect: pygame.Rect, player_id: int, hp: int):
        is_p1 = (player_id == 1)
        col = self.color_p1 if is_p1 else self.color_p2
        bg = (22, 46, 76) if is_p1 else (72, 24, 30)

        inner = rect.inflate(-6, -6)
        pygame.draw.rect(self.screen, bg, inner, border_radius=8)
        pygame.draw.rect(self.screen, col, inner, width=2, border_radius=8)

        # Biểu tượng pháo đài hình bát giác
        cx, cy = rect.center
        pts = [
            (cx - 12, cy - 16), (cx + 12, cy - 16),
            (cx + 16, cy - 12), (cx + 16, cy + 12),
            (cx + 12, cy + 16), (cx - 12, cy + 16),
            (cx - 16, cy + 12), (cx - 16, cy - 12),
        ]
        pygame.draw.polygon(self.screen, (34, 42, 58), pts)
        pygame.draw.polygon(self.screen, col, pts, width=2)

        lbl = self.font_medium.render(f"B{player_id}", True, (255, 255, 255))
        self.screen.blit(lbl, (cx - lbl.get_width() // 2, cy - lbl.get_height() // 2 - 2))

        # Thanh máu Base (9 HP)
        bar_w = rect.width - 14
        bar_x = rect.left + 7
        bar_y = rect.bottom - 9
        pygame.draw.rect(self.screen, (16, 20, 28), pygame.Rect(bar_x, bar_y, bar_w, 5), border_radius=2)
        ratio = max(0.0, min(1.0, hp / float(BASE_INIT_HP)))
        if ratio > 0:
            pygame.draw.rect(self.screen, col, pygame.Rect(bar_x, bar_y, int(bar_w * ratio), 5), border_radius=2)

    def _draw_tank(self, px: float, py: float, player_id: int, facing: str, hp: int):
        cx = int(px + self.tile_size // 2)
        cy = int(py + self.tile_size // 2)
        is_p1 = (player_id == 1)

        hull_col = (40, 128, 208) if is_p1 else (210, 58, 58)
        hull_hi = (88, 172, 245) if is_p1 else (245, 110, 108)
        hull_dark = (22, 74, 126) if is_p1 else (136, 32, 34)
        turret_col = (66, 156, 232) if is_p1 else (232, 86, 84)
        track_col = (28, 32, 42)

        pygame.draw.ellipse(self.screen, (14, 17, 24), pygame.Rect(cx - 19, cy - 15, 40, 34))

        if facing in ('UP', 'DOWN'):
            t_left = pygame.Rect(cx - 19, cy - 17, 7, 34)
            t_right = pygame.Rect(cx + 12, cy - 17, 7, 34)
            pygame.draw.rect(self.screen, track_col, t_left, border_radius=3)
            pygame.draw.rect(self.screen, track_col, t_right, border_radius=3)
            body = pygame.Rect(cx - 13, cy - 15, 26, 30)
        else:
            t_top = pygame.Rect(cx - 17, cy - 19, 34, 7)
            t_bot = pygame.Rect(cx - 17, cy + 12, 34, 7)
            pygame.draw.rect(self.screen, track_col, t_top, border_radius=3)
            pygame.draw.rect(self.screen, track_col, t_bot, border_radius=3)
            body = pygame.Rect(cx - 15, cy - 13, 30, 26)

        pygame.draw.rect(self.screen, hull_col, body, border_radius=6)
        pygame.draw.rect(self.screen, hull_hi, body.inflate(-4, -4), width=1, border_radius=4)
        pygame.draw.rect(self.screen, hull_dark, body, width=2, border_radius=6)

        dx, dy = DIRECTIONS[facing][1], DIRECTIONS[facing][0]
        barrel_end = (cx + dx * 22, cy + dy * 22)
        pygame.draw.line(self.screen, (205, 214, 230), (cx, cy), barrel_end, 5)
        pygame.draw.circle(self.screen, (240, 245, 255), barrel_end, 3)

        pygame.draw.circle(self.screen, turret_col, (cx, cy), 10)
        pygame.draw.circle(self.screen, hull_dark, (cx, cy), 10, width=2)
        lbl = self.font_small.render(f"P{player_id}", True, (255, 255, 255))
        self.screen.blit(lbl, (cx - lbl.get_width() // 2, cy - lbl.get_height() // 2))

        # Thanh máu Tank (6 HP)
        bar_w = 36
        bx0 = cx - bar_w // 2
        by0 = cy - 26
        pygame.draw.rect(self.screen, (18, 22, 30), pygame.Rect(bx0 - 1, by0 - 1, bar_w + 2, 6), border_radius=3)
        ratio = max(0.0, min(1.0, hp / float(TANK_INIT_HP)))
        if ratio > 0:
            hp_col = (46, 204, 113) if hp >= 3 else (243, 156, 18)
            pygame.draw.rect(self.screen, hp_col, pygame.Rect(bx0, by0, int(bar_w * ratio), 4), border_radius=2)

    def _draw_effects(self, ox: int, oy: int):
        now = pygame.time.get_ticks()
        still_traces = []
        for tr in self.active_traces:
            elapsed = now - tr['t0']
            if elapsed <= 210:
                sr, sc = tr['start']
                er, ec = tr['end']
                sx = ox + sc * self.tile_size + self.tile_size // 2
                sy = oy + sr * self.tile_size + self.tile_size // 2
                ex = ox + ec * self.tile_size + self.tile_size // 2
                ey = oy + er * self.tile_size + self.tile_size // 2
                t = min(1.0, elapsed / 140.0)
                bx = int(sx + (ex - sx) * t)
                by = int(sy + (ey - sy) * t)
                col = (120, 215, 255) if tr['owner'] == 1 else (255, 130, 120)
                pygame.draw.line(self.screen, col, (sx, sy), (bx, by), 4)
                pygame.draw.circle(self.screen, (255, 245, 170), (bx, by), 5)
                still_traces.append(tr)
        self.active_traces = still_traces

        alive = []
        for p in self.particles:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['vx'] *= 0.92
            p['vy'] *= 0.92
            p['life'] -= 1
            if p['life'] > 0:
                pygame.draw.circle(self.screen, p['color'], (int(p['x']), int(p['y'])), p['size'])
                alive.append(p)
        self.particles = alive

    def draw_board(self):
        ox, oy = 18, self.header_h + 14
        progress = self._get_anim_progress()

        frame = pygame.Rect(ox - 4, oy - 4, self.grid_w + 8, self.grid_h + 8)
        pygame.draw.rect(self.screen, (36, 44, 60), frame, border_radius=8)
        pygame.draw.rect(self.screen, self.color_border, frame, width=1, border_radius=8)

        st = self.env.state
        wmap = st.wall_dict()

        for r in range(st.height):
            for c in range(st.width):
                rect = pygame.Rect(ox + c * self.tile_size, oy + r * self.tile_size, self.tile_size, self.tile_size)
                pos = (r, c)
                if pos in st.borders:
                    self._draw_steel_wall(rect)
                elif pos in wmap:
                    self._draw_destructible_wall(rect, wmap[pos])
                elif pos == st.base1.pos:
                    self._draw_base(rect, 1, st.base1.hp)
                elif pos == st.base2.pos:
                    self._draw_base(rect, 2, st.base2.hp)
                else:
                    floor_col = (40, 46, 58) if (r + c) % 2 == 0 else (35, 40, 52)
                    pygame.draw.rect(self.screen, floor_col, rect)
                    pygame.draw.rect(self.screen, (30, 35, 46), rect, width=1)
                    if pos in self.scorch_marks:
                        pygame.draw.circle(self.screen, (26, 28, 34), rect.center, 10)

        for pid, tank, from_pos in ((1, st.tank1, self.p1_from), (2, st.tank2, self.p2_from)):
            if tank.hp <= 0:
                continue
            r, c = tank.pos
            if from_pos != (r, c) and progress < 1.0:
                dr = from_pos[0] + (r - from_pos[0]) * progress
                dc = from_pos[1] + (c - from_pos[1]) * progress
            else:
                dr, dc = float(r), float(c)
            self._draw_tank(ox + dc * self.tile_size, oy + dr * self.tile_size, pid, tank.facing, tank.hp)

        for b in st.bullets:
            bx = ox + b.pos[1] * self.tile_size + self.tile_size // 2
            by = oy + b.pos[0] * self.tile_size + self.tile_size // 2
            dx, dy = DIRECTIONS[b.direction][1], DIRECTIONS[b.direction][0]
            col = (120, 215, 255) if b.owner == 1 else (255, 130, 120)
            pygame.draw.line(self.screen, col, (bx - dx * 12, by - dy * 12), (bx + dx * 4, by + dy * 4), 4)
            pygame.draw.circle(self.screen, (255, 245, 170), (bx + dx * 4, by + dy * 4), 5)

        self._draw_effects(ox, oy)

    def _draw_btn(self, key: str, rect: pygame.Rect, label: str, active: bool = False, accent: bool = False):
        hover = rect.collidepoint(pygame.mouse.get_pos())
        if active:
            bg = self.color_accent
            fg = (18, 22, 32)
            border = (255, 228, 120)
        elif accent:
            bg = (44, 128, 90) if hover else (36, 102, 72)
            fg = self.color_text
            border = (78, 196, 134)
        else:
            bg = (52, 60, 78) if hover else (38, 44, 58)
            fg = self.color_text
            border = (90, 104, 134) if hover else self.color_border

        pygame.draw.rect(self.screen, bg, rect, border_radius=7)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=7)
        txt = self.font_small.render(label, True, fg)
        self.screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))
        self.ui_rects[key] = rect

    def draw_sidebar(self):
        self.ui_rects.clear()
        sx = self.grid_w + 30
        sy = self.header_h + 10
        sw = self.sidebar_width - 4
        sh = self.screen_h - sy - 16

        panel = pygame.Rect(sx, sy, sw, sh)
        pygame.draw.rect(self.screen, self.color_panel, panel, border_radius=12)
        pygame.draw.rect(self.screen, self.color_border, panel, width=1, border_radius=12)

        px = sx + 14
        iw = sw - 28
        cy = sy + 10

        st = self.env.state
        for pid, tank, base, st_info, name, col, bg_col in (
            (1, st.tank1, st.base1, self.stats1, "Human (WASD+F)" if self.human_p1 else self.agent1.name, self.color_p1, (24, 42, 66)),
            (2, st.tank2, st.base2, self.stats2, self.agent2.name, self.color_p2, (60, 28, 36)),
        ):
            card = pygame.Rect(px, cy, iw, 74)
            pygame.draw.rect(self.screen, bg_col, card, border_radius=9)
            pygame.draw.rect(self.screen, col, card, width=2, border_radius=9)

            self.screen.blit(self.font_large.render(f"P{pid}: {name}", True, self.color_text), (card.x + 10, card.y + 7))
            hp_txt = self.font_small.render(f"Tank {tank.hp}/{TANK_INIT_HP} | Base {base.hp}/{BASE_INIT_HP}", True, (110, 235, 160))
            self.screen.blit(hp_txt, (card.right - hp_txt.get_width() - 10, card.y + 9))

            hp_bg = pygame.Rect(card.x + 10, card.y + 30, iw - 20, 5)
            pygame.draw.rect(self.screen, (18, 22, 32), hp_bg, border_radius=3)
            ratio = max(0.0, min(1.0, (tank.hp + base.hp) / float(TANK_INIT_HP + BASE_INIT_HP)))
            if ratio > 0:
                pygame.draw.rect(self.screen, col, pygame.Rect(hp_bg.x, hp_bg.y, int(hp_bg.width * ratio), 5), border_radius=3)

            sub1 = f"Nước: {st_info['act']}  |  {st_info['ms']} ms"
            sub2 = f"Nodes: {st_info['nodes']}  |  Cắt tỉa: {st_info['pruned']}"
            self.screen.blit(self.font_small.render(sub1, True, self.color_muted), (card.x + 10, card.y + 40))
            self.screen.blit(self.font_small.render(sub2, True, self.color_muted), (card.x + 10, card.y + 55))
            cy = card.bottom + 8

        self.screen.blit(self.font_medium.render("Thuật toán Player 1 (MAX)", True, self.color_p1), (px, cy))
        cy += 18
        bw = (iw - 8) // 2
        for idx, (aid, alabel) in enumerate(ALGO_CHOICES):
            bx = px + (idx % 2) * (bw + 8)
            by = cy + (idx // 2) * 26
            self._draw_btn(f"p1_{aid}", pygame.Rect(bx, by, bw, 22), alabel, active=(not self.human_p1 and self.p1_id == aid))
        cy += 54

        self._draw_btn(
            "toggle_human",
            pygame.Rect(px, cy, iw, 24),
            "Chế độ: Người chơi (P1) vs AI" if self.human_p1 else "Chuyển sang: Người chơi (P1) vs AI",
            active=self.human_p1,
        )
        cy += 30

        self.screen.blit(self.font_medium.render("Thuật toán Player 2 (MIN)", True, self.color_p2), (px, cy))
        cy += 18
        for idx, (aid, alabel) in enumerate(ALGO_CHOICES):
            bx = px + (idx % 2) * (bw + 8)
            by = cy + (idx // 2) * 26
            self._draw_btn(f"p2_{aid}", pygame.Rect(bx, by, bw, 22), alabel, active=(self.p2_id == aid))
        cy += 56

        self.screen.blit(self.font_medium.render("Độ sâu:", True, self.color_text), (px, cy + 3))
        dw = 42
        for idx, dval in enumerate((2, 3, 4, 5)):
            dx = px + iw - (4 - idx) * (dw + 5) + 5
            self._draw_btn(f"depth_{dval}", pygame.Rect(dx, cy, dw, 22), f"d={dval}", active=(self.depth == dval))
        cy += 28

        self.screen.blit(self.font_medium.render("Bản đồ:", True, self.color_text), (px, cy + 3))
        mw_btn = 64
        for idx, (mkey, mlabel) in enumerate((('arena', 'Arena'), ('battle_city', 'City'), ('duel', 'Duel'))):
            mx = px + iw - (3 - idx) * (mw_btn + 5) + 5
            self._draw_btn(f"map_{mkey}", pygame.Rect(mx, cy, mw_btn, 22), mlabel, active=(self.map_name == mkey))
        cy += 28

        self.screen.blit(self.font_medium.render("Tốc độ:", True, self.color_text), (px, cy + 3))
        sw_btn = 64
        for idx, (slabel, _) in enumerate(self.speed_options):
            sx_b = px + iw - (3 - idx) * (sw_btn + 5) + 5
            self._draw_btn(f"spd_{idx}", pygame.Rect(sx_b, cy, sw_btn, 22), slabel, active=(self.speed_idx == idx))
        cy += 28

        if self.human_p1:
            self._draw_btn("ctrl_hint", pygame.Rect(px, cy, iw, 26), "WASD: Di chuyển | F: Bắn | Q: Đứng yên", accent=True)
        else:
            play_lbl = "Space: Tự động chạy" if self.is_paused else "Space: Tạm dừng"
            self._draw_btn("ctrl_space", pygame.Rect(px, cy, iw, 26), play_lbl, accent=True)
        cy += 30

        hw = (iw - 8) // 2
        self._draw_btn("ctrl_prev", pygame.Rect(px, cy, hw, 24), "<- Lùi 1 bước")
        self._draw_btn("ctrl_next", pygame.Rect(px + hw + 8, cy, hw, 24), "-> Tiến 1 bước")
        cy += 28

        self._draw_btn("ctrl_reset", pygame.Rect(px, cy, iw, 24), "R: Chơi lại từ đầu")

    def draw_game_over_modal(self):
        if not TankBattleEnv.is_terminal(self.env.state) or self._get_anim_progress() < 1.0:
            return
        ox, oy = 18, self.header_h + 14
        overlay = pygame.Surface((self.grid_w, self.grid_h), pygame.SRCALPHA)
        overlay.fill((10, 14, 22, 210))
        self.screen.blit(overlay, (ox, oy))

        mw, mh = min(400, self.grid_w - 20), 195
        mx = ox + (self.grid_w - mw) // 2
        my = oy + (self.grid_h - mh) // 2
        mrect = pygame.Rect(mx, my, mw, mh)
        pygame.draw.rect(self.screen, (24, 29, 42), mrect, border_radius=12)
        pygame.draw.rect(self.screen, self.color_accent, mrect, width=2, border_radius=12)

        u = TankBattleEnv.utility(self.env.state)
        if u > 0:
            win_txt, win_col = "PLAYER 1 (XANH) CHIẾN THẮNG!", self.color_p1
        elif u < 0:
            win_txt, win_col = "PLAYER 2 (ĐỎ) CHIẾN THẮNG!", self.color_p2
        else:
            win_txt, win_col = "TRẬN ĐẤU HÒA!", self.color_accent

        t1 = self.font_title.render("TRẬN ĐẤU KẾT THÚC", True, self.color_accent)
        t2 = self.font_large.render(win_txt, True, win_col)
        st = self.env.state
        t3 = self.font_regular.render(f"P1 (T:{st.tank1.hp}, B:{st.base1.hp})  -  P2 (T:{st.tank2.hp}, B:{st.base2.hp})", True, self.color_text)
        t4 = self.font_small.render("Nhấn [R] để chơi lại hoặc [<-] để lùi bước", True, self.color_muted)

        self.screen.blit(t1, (mx + (mw - t1.get_width()) // 2, my + 24))
        self.screen.blit(t2, (mx + (mw - t2.get_width()) // 2, my + 66))
        self.screen.blit(t3, (mx + (mw - t3.get_width()) // 2, my + 108))
        self.screen.blit(t4, (mx + (mw - t4.get_width()) // 2, my + 148))

    def _handle_click(self, pos: Tuple[int, int]):
        for key, rect in self.ui_rects.items():
            if not rect.collidepoint(pos):
                continue
            if key.startswith('p1_'):
                self.human_p1 = False
                self.p1_id = key[3:]
                self._reload_agents()
            elif key.startswith('p2_'):
                self.p2_id = key[3:]
                self._reload_agents()
            elif key == 'toggle_human':
                self.human_p1 = not self.human_p1
            elif key.startswith('depth_'):
                self.depth = int(key.split('_')[1])
                self._reload_agents()
            elif key.startswith('map_'):
                self._switch_map(key[4:])
            elif key.startswith('spd_'):
                self.speed_idx = int(key.split('_')[1])
                self.step_delay = self.speed_options[self.speed_idx][1]
            elif key == 'ctrl_space':
                self.is_paused = not self.is_paused
            elif key == 'ctrl_prev':
                self.is_paused = True
                self.undo_turn()
            elif key == 'ctrl_next':
                self.is_paused = True
                self.step_ai_turn()
            elif key == 'ctrl_reset':
                self.reset_game()
            break

    def run(self):
        running = True
        while running:
            now = pygame.time.get_ticks()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.is_paused = not self.is_paused
                    elif event.key == pygame.K_RIGHT:
                        self.is_paused = True
                        self.step_ai_turn()
                    elif event.key == pygame.K_LEFT:
                        self.is_paused = True
                        self.undo_turn()
                    elif event.key == pygame.K_r:
                        self.reset_game()
                    elif self.human_p1 and self.env.state.turn == 1:
                        key_map = {
                            pygame.K_w: 'MOVE_UP',
                            pygame.K_s: 'MOVE_DOWN',
                            pygame.K_a: 'MOVE_LEFT',
                            pygame.K_d: 'MOVE_RIGHT',
                            pygame.K_f: 'FIRE',
                            pygame.K_q: 'STAY',
                        }
                        if event.key in key_map:
                            self.step_human_action(key_map[event.key])

            if not TankBattleEnv.is_terminal(self.env.state):
                if self.human_p1 and self.env.state.turn == 2:
                    if now - self.human_ai_wait_since >= 260:
                        self.step_ai_turn()
                        self.last_step_time = now
                elif not self.is_paused and not (self.human_p1 and self.env.state.turn == 1):
                    if now - self.last_step_time >= self.step_delay:
                        self.step_ai_turn()
                        self.last_step_time = now

            self.screen.fill(self.color_bg)
            self.draw_header()
            self.draw_board()
            self.draw_game_over_modal()
            self.draw_sidebar()
            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()
