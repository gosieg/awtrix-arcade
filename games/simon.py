from __future__ import annotations

import random
from awtrix.matrix import Matrix32x8
from games.base import Game

PADS_4 = [
    {"key": "LEFT", "x": 0, "w": 8, "on": "#ef4444", "off": "#450a0a", "rtttl": "s1:d=8,o=5,b=240:c"},
    {"key": "UP", "x": 8, "w": 8, "on": "#22c55e", "off": "#052e16", "rtttl": "s2:d=8,o=5,b=240:e"},
    {"key": "DOWN", "x": 16, "w": 8, "on": "#3b82f6", "off": "#172554", "rtttl": "s3:d=8,o=5,b=240:g"},
    {"key": "RIGHT", "x": 24, "w": 8, "on": "#eab308", "off": "#422006", "rtttl": "s4:d=8,o=6,b=240:c"},
]

PADS_3 = [
    {"key": "BTN_LEFT", "x": 1, "w": 10, "on": "#ef4444", "off": "#450a0a", "rtttl": "s1:d=8,o=5,b=240:c"},
    {"key": "BTN_MID", "x": 11, "w": 10, "on": "#22c55e", "off": "#052e16", "rtttl": "s2:d=8,o=5,b=240:e"},
    {"key": "BTN_RIGHT", "x": 21, "w": 10, "on": "#3b82f6", "off": "#172554", "rtttl": "s3:d=8,o=5,b=240:g"},
]


class SimonGame(Game):
    name = "SIMON"
    short_label = "SIMON"
    icon_color = "#22c55e"
    supports_3_button = True

    def __init__(self) -> None:
        super().__init__()
        self.reset()

    def reset(self) -> None:
        self.mode_3btn = False
        self.seq: list[int] = []
        self.player_idx = 0
        self.phase = "idle"  # idle | show | input | over
        self.lit_pad = -1
        self.timer = 0.0
        self.show_idx = 0
        self.show_lit = False

    def _pads(self) -> list[dict]:
        return PADS_3 if self.mode_3btn else PADS_4

    def _start_game(self, use_3btn: bool) -> None:
        self.mode_3btn = use_3btn
        self.seq = [random.randrange(len(self._pads()))]
        self._begin_show()

    def _begin_show(self) -> None:
        self.phase = "show"
        self.player_idx = 0
        self.show_idx = 0
        self.show_lit = False
        self.lit_pad = -1
        self.timer = 0.25

    def handle_input(self, action: str) -> None:
        if self.phase in ("idle", "over"):
            if action in ("BTN_LEFT", "BTN_MID", "BTN_RIGHT"):
                self._start_game(use_3btn=True)
            elif action in ("A", "UP", "DOWN", "LEFT", "RIGHT"):
                self._start_game(use_3btn=False)
            return

        if self.phase != "input":
            return

        pads = self._pads()
        pad_idx = next((i for i, p in enumerate(pads) if p["key"] == action), -1)
        if pad_idx == -1:
            return

        self.lit_pad = pad_idx
        self.timer = 0.18

        if pad_idx == self.seq[self.player_idx]:
            self.pending_rtttl = pads[pad_idx]["rtttl"]
            self.player_idx += 1
            if self.player_idx >= len(self.seq):
                self.seq.append(random.randrange(len(pads)))
                self._begin_show()
                self.timer = 0.5
        else:
            self.pending_rtttl = "fail:d=4,o=4,b=180:c"
            self.phase = "over"

    def update(self, dt: float) -> None:
        if self.phase == "input" and self.lit_pad != -1:
            self.timer -= dt
            if self.timer <= 0:
                self.lit_pad = -1
        elif self.phase == "show":
            self.timer -= dt
            if self.timer > 0:
                return
            if self.show_lit:
                self.lit_pad = -1
                self.show_lit = False
                self.show_idx += 1
                self.timer = 0.15
            elif self.show_idx >= len(self.seq):
                self.lit_pad = -1
                self.phase = "input"
            else:
                pad = self.seq[self.show_idx]
                self.lit_pad = pad
                self.show_lit = True
                self.pending_rtttl = self._pads()[pad]["rtttl"]
                self.timer = 0.35

    def render(self, m: Matrix32x8) -> None:
        m.clear()
        for i, p in enumerate(self._pads()):
            col = p["on"] if self.lit_pad == i else p["off"]
            m.fill_rect(p["x"] + 1, 1, p["w"] - 2, 6, col)
        if self.phase == "idle":
            m.draw_text(4, 2, "SIMON", "#ffffff")
        elif self.phase == "over":
            m.draw_text(2, 2, f"END {max(0, len(self.seq) - 1)}", "#ffffff")
