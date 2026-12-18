from __future__ import annotations

import random
from awtrix.matrix import Matrix32x8
from games.base import Game

TETROMINOES = [
    ("#06b6d4", [(0, 0), (0, 1), (0, 2), (0, 3)]),  # I
    ("#eab308", [(0, 0), (1, 0), (0, 1), (1, 1)]),  # O
    ("#a855f7", [(0, 0), (0, 1), (0, 2), (1, 1)]),  # T
    ("#22c55e", [(0, 0), (0, 1), (1, 1), (1, 2)]),  # S
    ("#ef4444", [(1, 0), (1, 1), (0, 1), (0, 2)]),  # Z
    ("#3b82f6", [(0, 0), (0, 1), (0, 2), (1, 0)]),  # L
    ("#f97316", [(0, 0), (0, 1), (0, 2), (1, 2)]),  # J
]

WELL_W = 25


class SidewaysTetrisGame(Game):
    name = "TETRIS"
    short_label = "TETRI"
    icon_color = "#06b6d4"
    supports_3_button = True

    def __init__(self) -> None:
        super().__init__()
        self.reset()

    def reset(self) -> None:
        self.board: list[list[str | None]] = [[None] * WELL_W for _ in range(8)]
        self.lines = 0
        self.over = False
        self.drop_timer = 0.0
        self.next_idx = random.randrange(len(TETROMINOES))
        self._spawn()

    def _spawn(self) -> None:
        color, cells = TETROMINOES[self.next_idx]
        self.next_idx = random.randrange(len(TETROMINOES))
        self.p_color = color
        self.p_cells = list(cells)
        self.px = WELL_W - 2
        self.py = 2
        if self._collides(self.px, self.py, self.p_cells):
            self.over = True
            self.pending_rtttl = "over:d=4,o=4,b=160:g,c"

    def _collides(self, px: int, py: int, cells: list[tuple[int, int]]) -> bool:
        for dx, dy in cells:
            x, y = px + dx, py + dy
            if x < 0 or y < 0 or y >= 8:
                return True
            if x < WELL_W and self.board[y][x] is not None:
                return True
        return False

    def _rotate(self) -> None:
        rot = [(-dy, dx) for dx, dy in self.p_cells]
        min_x = min(x for x, _ in rot)
        min_y = min(y for _, y in rot)
        norm = [(x - min_x, y - min_y) for x, y in rot]
        for dy in (0, -1, 1, -2):
            if not self._collides(self.px, self.py + dy, norm):
                self.p_cells = norm
                self.py += dy
                return

    def _lock(self) -> None:
        for dx, dy in self.p_cells:
            x, y = self.px + dx, self.py + dy
            if 0 <= x < WELL_W and 0 <= y < 8:
                self.board[y][x] = self.p_color

        cleared = 0
        x = 0
        while x < WELL_W:
            if all(self.board[y][x] is not None for y in range(8)):
                cleared += 1
                for y in range(8):
                    for sx in range(x, WELL_W - 1):
                        self.board[y][sx] = self.board[y][sx + 1]
                    self.board[y][WELL_W - 1] = None
            else:
                x += 1

        if cleared > 0:
            self.lines += cleared
            self.pending_rtttl = "line:d=8,o=5,b=220:c,e,g"
        self._spawn()

    def _step_left(self) -> None:
        if not self._collides(self.px - 1, self.py, self.p_cells):
            self.px -= 1
        else:
            self._lock()

    def handle_input(self, action: str) -> None:
        if self.over:
            if action in ("A", "B", "BTN_MID", "BTN_LEFT", "BTN_RIGHT"):
                self.reset()
            return

        if action in ("UP", "BTN_LEFT") and not self._collides(self.px, self.py - 1, self.p_cells):
            self.py -= 1
        elif action in ("DOWN", "BTN_RIGHT") and not self._collides(self.px, self.py + 1, self.p_cells):
            self.py += 1
        elif action == "LEFT":
            self._step_left()
        elif action in ("A", "RIGHT", "BTN_MID"):
            self._rotate()
        elif action == "B":
            while not self._collides(self.px - 1, self.py, self.p_cells):
                self.px -= 1
            self._lock()

    def update(self, dt: float) -> None:
        if self.over:
            return
        self.drop_timer += dt
        interval = max(0.25, 0.7 - self.lines * 0.03)
        if self.drop_timer >= interval:
            self.drop_timer = 0.0
            self._step_left()

    def render(self, m: Matrix32x8) -> None:
        m.clear()
        for y in range(8):
            for x in range(WELL_W):
                m.set_px(x, y, self.board[y][x] or "#12151e")
        if not self.over:
            for dx, dy in self.p_cells:
                m.set_px(self.px + dx, self.py + dy, self.p_color)
        for y in range(8):
            m.set_px(25, y, "#262b38")
        n_col, n_cells = TETROMINOES[self.next_idx]
        for dx, dy in n_cells:
            m.set_px(28 + dx, 1 + dy, n_col)
        for i in range(min(5, self.lines)):
            m.set_px(27 + i, 7, "#22c55e")
