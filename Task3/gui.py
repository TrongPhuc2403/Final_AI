"""PyGame visualisation of Kakuro solving: candidate domains, constraint propagation and backtracking.

Keys: SPACE play/pause | RIGHT step | LEFT undo-to-start (restart) | UP/DOWN speed |
      1-5 choose solver configuration | N next puzzle | R restart | ESC quit
Colours: grey digits = remaining candidates, black bold = assigned, green flash = value just pruned,
         red = backtrack step.
"""
from __future__ import annotations

import glob, os, sys

D = os.path.dirname(os.path.abspath(__file__))
from models import KakuroPuzzle
from solver import KakuroSolver, Recorder, bits, FULL

CELL = 56


def _record(p: KakuroPuzzle, cfg: dict):
    rec = Recorder()
    sol, st = KakuroSolver(p, recorder=rec, time_limit=10, **cfg).solve()
    return rec, sol, st


def run_gui(path: str, headless_frames: int = 0, shot: str = "") -> None:
    import pygame
    from main import CONFIGS
    pygame.init()
    files = sorted(glob.glob(os.path.join(D, "puzzles", "*.txt")))
    ap_ = os.path.abspath(path)
    if ap_ not in files:          # puzzle given from outside puzzles/: show it first
        files.insert(0, ap_)
    idx = files.index(ap_)
    names = list(CONFIGS)
    ci = len(names) - 1

    def load():
        p = KakuroPuzzle.from_file(files[idx])
        rec, sol, st = _record(p, CONFIGS[names[ci]])
        return p, rec, sol, st

    p, rec, sol, st = load()
    W = max(p.cols * CELL + 40, 760)
    screen = pygame.display.set_mode((W, p.rows * CELL + 140))
    pygame.display.set_caption("Kakuro CSP - constraint propagation & backtracking")
    big, small, tiny = (pygame.font.SysFont("arial", s) for s in (28, 16, 11))
    state = {}; pos = 0; playing = False; speed = 5; note = ""; last_changed = set(); clock = pygame.time.Clock()
    total = len(rec.events)

    def reset():
        nonlocal state, pos, note, last_changed, total
        state = {}; pos = 0; note = ""; last_changed = set(); total = len(rec.events)

    def step():
        nonlocal pos, note, last_changed
        if pos >= len(rec.events):
            return False
        note, changes = rec.events[pos]; pos += 1
        last_changed = set()
        for cell, m, v in changes:
            if state.get(cell, (FULL, 0))[0] != m:
                last_changed.add(cell)
            state[cell] = (m, v)
        return True

    reset()
    frame = 0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE: return
                elif e.key == pygame.K_SPACE: playing = not playing
                elif e.key == pygame.K_RIGHT: step()
                elif e.key in (pygame.K_LEFT, pygame.K_r): reset(); playing = False
                elif e.key == pygame.K_UP: speed = min(500, speed * 2)
                elif e.key == pygame.K_DOWN: speed = max(1, speed // 2)
                elif e.key == pygame.K_n:
                    idx = (idx + 1) % len(files); p, rec, sol, st = load(); reset(); playing = False
                    screen = pygame.display.set_mode((max(p.cols * CELL + 40, 760), p.rows * CELL + 140))
                elif pygame.K_1 <= e.key <= pygame.K_5 and e.key - pygame.K_1 < len(names):
                    ci = e.key - pygame.K_1; p, rec, sol, st = load(); reset(); playing = False
        if playing:
            for _ in range(max(1, speed // 10)):
                if not step(): playing = False; break
        screen.fill((245, 245, 240))
        ox, oy = 20, 20
        for r in range(p.rows):
            for c in range(p.cols):
                rect = pygame.Rect(ox + c * CELL, oy + r * CELL, CELL, CELL)
                k = p.kind[r][c]
                if k == "W":
                    m, v = state.get((r, c), (FULL, 0))
                    col = (255, 245, 170) if (r, c) in last_changed else (255, 255, 255)
                    if note.startswith("backtrack") and (r, c) in last_changed: col = (255, 190, 190)
                    pygame.draw.rect(screen, col, rect)
                    if v:
                        t = big.render(str(v), True, (0, 0, 0)); screen.blit(t, t.get_rect(center=rect.center))
                    else:
                        for d in bits(m):
                            x = rect.x + 4 + ((d - 1) % 3) * (CELL - 8) // 3; y = rect.y + 3 + ((d - 1) // 3) * (CELL - 6) // 3
                            screen.blit(tiny.render(str(d), True, (110, 110, 110)), (x, y))
                else:
                    pygame.draw.rect(screen, (40, 40, 50), rect)
                    if k == "C":
                        d, a = p.clues[(r, c)]
                        pygame.draw.line(screen, (200, 200, 200), rect.topleft, rect.bottomright)
                        if a: screen.blit(small.render(str(a), True, (255, 255, 255)), (rect.right - 24, rect.y + 3))
                        if d: screen.blit(small.render(str(d), True, (255, 255, 255)), (rect.x + 4, rect.bottom - 20))
                pygame.draw.rect(screen, (90, 90, 90), rect, 1)
        y0 = oy + p.rows * CELL + 10
        txt = [f"{p.name} | {names[ci]}  (keys 1-{len(names)})",
               f"event {pos}/{total}{' (truncated)' if rec.truncated else ''} | nodes={st.nodes} backtracks={st.backtracks} "
               f"revisions={st.revisions} prunings={st.prunings} time={st.time_ms:.1f}ms | speed {speed}",
               f"last: {note}   [SPACE play/pause, RIGHT step, R restart, UP/DOWN speed, N next puzzle]"]
        for i, t in enumerate(txt):
            screen.blit(small.render(t, True, (20, 20, 20)), (20, y0 + i * 22))
        pygame.display.flip(); clock.tick(60); frame += 1
        if headless_frames:
            if frame == 2:
                playing = True; speed = 500
            if frame >= headless_frames:
                if shot: pygame.image.save(screen, shot)
                return
