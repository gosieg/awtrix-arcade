from __future__ import annotations

import random
from awtrix.matrix import Matrix32x8
from games.base import Game


class LockpickGame(Game):
    name = "LOCKPICK"
    short_label = "LOCK"
    icon_color = "#facc15"
    supports_3_button = True

    def __init__(self) -> None:
        super().__init__()
        self.reset()

    def reset(self) -> None:
        self.target = random.randint(1, 254)
        v = self.target
        steps = random.randint(4, 6)
        for _ in range(steps):
            op = random.randrange(4)
            if op == 0:
                v = ((v << 1) | (v >> 7)) & 0xFF
            elif op == 1:
                v = ((v >> 1) | ((v & 1) << 7)) & 0xFF
            elif op == 2:
                v ^= 0x55
            else:
                v ^= 0x01
        if v == self.target:
            v ^= 0x01
        self.current = v
        self.moves = 0
        self.par = steps
        self.won = False

    def handle_input(self, action: str) -> None:
        if self.won:
            if action in ("A", "B", "BTN_MID", "BTN_LEFT", "BTN_RIGHT"):
                self.reset()
            return

        if action == "B":
            self.reset()
            return

        if action in ("LEFT", "BTN_LEFT"):
            self.current = ((self.current << 1) | (self.current >> 7)) & 0xFF
        elif action == "RIGHT":
            self.current = ((self.current >> 1) | ((self.current & 1) << 7)) & 0xFF
        elif action == "UP":
            self.current = (self.current ^ 0x55) & 0xFF
        elif action in ("DOWN", "BTN_MID"):
            self.current = (~self.current) & 0xFF
        elif action in ("A", "BTN_RIGHT"):
            self.current = (self.current ^ 0x01) & 0xFF
        else:
            return

        self.moves += 1
        if self.current == self.target:
            self.won = True
            self.pending_rtttl = "open:d=8,o=5,b=220:e,g,b,e6"
        else:
            self.pending_rtttl = "tick:d=32,o=5,b=240:c"

    def render(self, m: Matrix32x8) -> None:
        m.clear()
        matches = 0
        for b in range(7, -1, -1):
            x = (7 - b) * 2
            t_on = (self.target >> b) & 1
            c_on = (self.current >> b) & 1
            if t_on == c_on:
                matches += 1
            t_col = "#facc15" if t_on else "#1e293b"
            c_col = ("#22c55e" if c_on else "#1e293b") if self.won else ("#38bdf8" if c_on else "#1e293b")
            m.set_px(x, 1, t_col)
            m.set_px(x, 2, t_col)
            m.set_px(x, 4, c_col)
            m.set_px(x, 5, c_col)
            m.set_px(x, 7, "#22c55e" if t_on == c_on else "#ef4444")

        for y in range(8):
            m.set_px(16, y, "#262b38")

        mv = f"{min(99, self.moves):02d}"
        m.draw_text(18, 0, mv, "#22c55e" if self.won else "#f8fafc")

        lock_col = "#22c55e" if self.won else "#f59e0b"
        if self.won:
            m.set_px(29, 0, lock_col)
            m.set_px(30, 0, lock_col)
            m.set_px(31, 1, lock_col)
        else:
            m.set_px(28, 0, lock_col)
            m.set_px(29, 0, lock_col)
            m.set_px(30, 0, lock_col)
            m.set_px(28, 1, lock_col)
            m.set_px(30, 1, lock_col)
        m.fill_rect(27, 2, 5, 3, lock_col)
        m.set_px(29, 3, "#000000")

        for i in range(8):
            px = 18 + int(i * 1.75)
            col = "#22c55e" if i < matches else "#1e293b"
            m.set_px(px, 6, col)
            m.set_px(px, 7, col)
