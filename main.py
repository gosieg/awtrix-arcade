from __future__ import annotations

import argparse
import queue
import signal
import sys
import time

from awtrix.matrix import Matrix32x8
from config import Config
from games.base import Game
from games.lockpick import LockpickGame
from games.mastermind import MastermindGame
from games.simon import SimonGame
from games.snake import PuzzleSnakeGame
from games.tetris import SidewaysTetrisGame
from inputs.evdev_input import EvdevInputReader
from inputs.keyboard_input import StdinKeyboardReader


class ArcadeApp:
    def __init__(self, cfg: Config, dry_run: bool = False) -> None:
        self.cfg = cfg
        self.dry_run = dry_run
        self.matrix = Matrix32x8()
        self.input_queue: queue.Queue[str] = queue.Queue()
        self.games: list[Game] = [
            SimonGame(),
            SidewaysTetrisGame(),
            PuzzleSnakeGame(),
            MastermindGame(),
            LockpickGame(),
        ]
        self.menu_idx = 0
        self.active_game: Game | None = None
        self.running = True
        if dry_run:
            self.mqtt = None
        else:
            from awtrix.mqtt_client import AwtrixMQTT
            self.mqtt = AwtrixMQTT(cfg, self.input_queue)
        self.evdev = EvdevInputReader(self.input_queue, cfg.evdev_match)
        self.keyboard = StdinKeyboardReader(self.input_queue)

    def handle_action(self, action: str) -> None:
        if action == "EXIT":
            self.running = False
            return
        if action == "MENU":
            self.active_game = None
            return

        if self.active_game is None:
            if action in ("LEFT", "UP", "BTN_LEFT"):
                self.menu_idx = (self.menu_idx - 1) % len(self.games)
            elif action in ("RIGHT", "DOWN", "BTN_RIGHT"):
                self.menu_idx = (self.menu_idx + 1) % len(self.games)
            elif action in ("A", "BTN_MID"):
                self.active_game = self.games[self.menu_idx]
                self.active_game.reset()
        else:
            self.active_game.handle_input(action)

    def render(self) -> None:
        if self.active_game is None:
            self._render_menu()
        else:
            self.active_game.render(self.matrix)

    def _render_menu(self) -> None:
        self.matrix.clear()
        g = self.games[self.menu_idx]
        # Colored 4x4 icon on left + game short label
        self.matrix.fill_rect(1, 1, 4, 4, g.icon_color)
        self.matrix.draw_text(7, 1, g.short_label, "#ffffff")
        # 5-dot page indicator along bottom
        for i, game in enumerate(self.games):
            col = game.icon_color if i == self.menu_idx else "#334155"
            self.matrix.set_px(7 + i * 3, 7, col)
            self.matrix.set_px(8 + i * 3, 7, col)

    def step(self, dt: float) -> None:
        while not self.input_queue.empty():
            self.handle_action(self.input_queue.get_nowait())

        if self.active_game is not None:
            self.active_game.update(dt)
            sound = self.active_game.pop_sound()
            if sound and self.mqtt:
                self.mqtt.play_rtttl(sound)

        self.render()
        if self.mqtt:
            self.mqtt.push_frame(self.matrix.to_draw_commands(), self.matrix.snapshot())

    def run(self) -> None:
        if self.mqtt:
            self.mqtt.connect()
            self.mqtt.switch_to_arcade()
        self.evdev.start()
        self.keyboard.start()

        interval = 1.0 / max(1, self.cfg.fps)
        last = time.monotonic()
        try:
            while self.running:
                now = time.monotonic()
                dt = now - last
                last = now
                self.step(dt)
                if self.dry_run:
                    sys.stdout.write("\x1b[H\x1b[2J" + self.matrix.to_ansi() + "\n")
                    sys.stdout.flush()
                elapsed = time.monotonic() - now
                if elapsed < interval:
                    time.sleep(interval - elapsed)
        finally:
            self.keyboard.stop()
            self.evdev.stop()
            if self.mqtt:
                self.mqtt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="AWTRIX 32x8 Arcade")
    parser.add_argument("--sim", action="store_true", help="Render in terminal without MQTT")
    args = parser.parse_args()

    cfg = Config()
    app = ArcadeApp(cfg, dry_run=args.sim)

    def _sig(_signum, _frame) -> None:
        app.running = False

    signal.signal(signal.SIGINT, _sig)
    signal.signal(signal.SIGTERM, _sig)
    app.run()


if __name__ == "__main__":
    main()
