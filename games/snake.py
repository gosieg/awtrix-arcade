from __future__ import annotations

from awtrix.matrix import Matrix32x8
from games.base import Game

SNAKE_LEVELS = [
    {
        "start": [(2, 3), (1, 3), (0, 3)],
        "dir": (1, 0),
        "walls": [(5, 0), (5, 1), (5, 2), (5, 5), (5, 6), (5, 7), (10, 2), (10, 3), (10, 4), (10, 5)],
        "apples": [(8, 1), (8, 6), (13, 3)],
    },
    {
        "start": [(1, 1), (0, 1)],
        "dir": (1, 0),
        "walls": [(3, 0), (3, 1), (3, 2), (3, 3), (7, 4), (7, 5), (7, 6), (7, 7), (11, 1), (11, 2), (11, 3), (11, 4)],
        "apples": [(1, 6), (5, 1), (9, 6), (14, 2)],
    },
    {
        "start": [(7, 4), (7, 5), (7, 6)],
        "dir": (0, -1),
        "walls": [(4, 2), (5, 2), (6, 2), (9, 2), (10, 2), (11, 2), (4, 5), (5, 5), (10, 5), (11, 5)],
        "apples": [(1, 1), (14, 1), (1, 6), (14, 6)],
    },
    {
        "start": [(1, 4), (0, 4)],
        "dir": (1, 0),
        "walls": [(4, 0), (4, 1), (4, 2), (4, 4), (4, 5), (4, 6), (9, 1), (9, 2), (9, 3), (9, 5), (9, 6), (9, 7)],
        "apples": [(2, 1), (6, 3), (7, 6), (12, 1), (14, 5)],
    },
]


class PuzzleSnakeGame(Game):
    name = "SNAKE"
    short_label = "SNAKE"
    icon_color = "#ef4444"
    supports_3_button = False

    def __init__(self) -> None:
        super().__init__()
        self.level_idx = 0
        self.reset()

    def reset(self, idx: int | None = None) -> None:
        if idx is not None:
            self.level_idx = idx % len(SNAKE_LEVELS)
        lvl = SNAKE_LEVELS[self.level_idx]
        self.body = list(lvl["start"])
        self.dir = lvl["dir"]
        self.next_dir = lvl["dir"]
        self.walls = set(lvl["walls"])
        self.apples = list(lvl["apples"])
        self.state = "playing"  # playing | won | dead
        self.step_timer = 0.0
        self.tick = 0

    def handle_input(self, action: str) -> None:
        if self.state == "won" and action in ("A", "B"):
            self.reset(self.level_idx + 1)
            return
        if self.state == "dead" and action in ("A", "B"):
            self.reset(self.level_idx)
            return
        if action == "B":
            self.reset(self.level_idx)
            return

        dirs = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
        d = dirs.get(action)
        if d and self.state == "playing":
            if d[0] != -self.dir[0] or d[1] != -self.dir[1]:
                self.next_dir = d

    def update(self, dt: float) -> None:
        self.tick += 1
        if self.state != "playing":
            return
        self.step_timer += dt
        speed = max(0.18, 0.30 - self.level_idx * 0.03)
        if self.step_timer < speed:
            return
        self.step_timer = 0.0

        self.dir = self.next_dir
        hx, hy = self.body[0]
        nx, ny = hx + self.dir[0], hy + self.dir[1]

        if not (0 <= nx < 16 and 0 <= ny < 8) or (nx, ny) in self.walls:
            self.state = "dead"
            self.pending_rtttl = "rip:d=4,o=4,b=160:c"
            return

        will_grow = (nx, ny) in self.apples
        check_body = self.body if will_grow else self.body[:-1]
        if (nx, ny) in check_body:
            self.state = "dead"
            self.pending_rtttl = "rip:d=4,o=4,b=160:c"
            return

        self.body.insert(0, (nx, ny))
        if will_grow:
            self.apples.remove((nx, ny))
            if not self.apples:
                self.state = "won"
                self.pending_rtttl = "win:d=8,o=5,b=220:c,e,g,c6"
            else:
                self.pending_rtttl = "eat:d=16,o=5,b=240:g"
        else:
            self.body.pop()

    def render(self, m: Matrix32x8) -> None:
        m.clear()
        m.fill_rect(0, 0, 16, 8, "#12151e")
        for wx, wy in self.walls:
            m.set_px(wx, wy, "#475569")
        pulse = (self.tick // 6) % 2 == 0
        for ax, ay in self.apples:
            m.set_px(ax, ay, "#ef4444" if pulse else "#f97316")
        for i in range(len(self.body) - 1, -1, -1):
            bx, by = self.body[i]
            col = "#ef4444" if self.state == "dead" else ("#38bdf8" if i == 0 else "#22c55e")
            m.set_px(bx, by, col)
        for y in range(8):
            m.set_px(16, y, "#262b38")
        if self.state == "won":
            m.draw_text(19, 1, "WIN", "#22c55e")
        elif self.state == "dead":
            m.draw_text(19, 1, "RIP", "#ef4444")
        else:
            m.draw_text(19, 1, f"L{self.level_idx + 1}", "#94a3b8")
            for i in range(len(self.apples)):
                m.set_px(19 + i * 2, 7, "#ef4444")
