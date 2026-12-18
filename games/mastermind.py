from __future__ import annotations

import random
from awtrix.matrix import Matrix32x8
from games.base import Game

MM_COLORS = ["#ef4444", "#22c55e", "#3b82f6", "#eab308", "#06b6d4", "#d946ef"]


class MastermindGame(Game):
    name = "MASTERMIND"
    short_label = "MASTR"
    icon_color = "#d946ef"
    supports_3_button = True

    def __init__(self) -> None:
        super().__init__()
        self.reset()

    def reset(self) -> None:
        self.secret = [random.randrange(len(MM_COLORS)) for _ in range(4)]
        self.guesses: list[tuple[list[int], int, int]] = []
        self.current = [0, 1, 2, 3]
        self.slot = 0
        self.state = "playing"  # playing | won | lost
        self.tick = 0

    def _submit(self) -> None:
        guess = list(self.current)
        exact = 0
        partial = 0
        s_rem, g_rem = [], []
        for i in range(4):
            if guess[i] == self.secret[i]:
                exact += 1
            else:
                s_rem.append(self.secret[i])
                g_rem.append(guess[i])
        for g in g_rem:
            if g in s_rem:
                partial += 1
                s_rem.remove(g)
        self.guesses.append((guess, exact, partial))
        if exact == 4:
            self.state = "won"
            self.pending_rtttl = "win:d=8,o=5,b=200:c,e,g,c6"
        elif len(self.guesses) >= 7:
            self.state = "lost"
            self.pending_rtttl = "lose:d=4,o=4,b=160:g,c"
        else:
            self.pending_rtttl = "step:d=16,o=5,b=240:g"

    def handle_input(self, action: str) -> None:
        if self.state != "playing":
            if action in ("A", "B", "BTN_MID", "BTN_LEFT", "BTN_RIGHT"):
                self.reset()
            return

        if action == "UP":
            self.slot = (self.slot - 1) % 4
        elif action == "DOWN":
            self.slot = (self.slot + 1) % 4
        elif action in ("RIGHT", "BTN_RIGHT"):
            self.current[self.slot] = (self.current[self.slot] + 1) % len(MM_COLORS)
        elif action in ("LEFT", "BTN_LEFT"):
            self.current[self.slot] = (self.current[self.slot] - 1) % len(MM_COLORS)
        elif action == "A":
            self._submit()
        elif action == "BTN_MID":
            # 3-button mode: middle advances slot, submits after 4th slot
            if self.slot < 3:
                self.slot += 1
            else:
                self.slot = 0
                self._submit()

    def update(self, dt: float) -> None:
        self.tick += 1

    def render(self, m: Matrix32x8) -> None:
        m.clear()
        for y in range(8):
            m.set_px(11, y, "#262b38")

        blink = (self.tick // 6) % 2 == 0
        for r in range(4):
            c = MM_COLORS[self.current[r]]
            m.set_px(2, r, c)
            m.set_px(3, r, c)
            if self.state == "playing" and r == self.slot and blink:
                m.set_px(1, r, "#ffffff")
                m.set_px(4, r, "#ffffff")

        if self.state == "won":
            m.draw_text(4, 2, "OK", "#4ade80")
        elif self.state == "lost":
            for r in range(4):
                m.set_px(8, r, MM_COLORS[self.secret[r]])
            m.draw_text(5, 3, "X", "#ef4444")
        else:
            m.draw_text(7, 1, str(7 - len(self.guesses)), "#94a3b8")

        for i in range(7):
            gx = 12 + i * 3
            if i < len(self.guesses):
                guess, exact, partial = self.guesses[i]
                for r in range(4):
                    m.set_px(gx, r, MM_COLORS[guess[r]])
                    fb = "#1a1f2e"
                    if r < exact:
                        fb = "#ffffff"
                    elif r < exact + partial:
                        fb = "#f97316"
                    m.set_px(gx + 1, r, fb)
                m.set_px(gx, 5, "#334155")
                m.set_px(gx + 1, 5, "#334155")
            else:
                for r in range(4):
                    m.set_px(gx, r, "#1a1f2e")
                if i == len(self.guesses) and self.state == "playing":
                    m.set_px(gx, 5, "#38bdf8")
