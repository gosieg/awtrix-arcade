import queue
import unittest

from config import Config
from main import ArcadeApp


class TestAwtrixArcade(unittest.TestCase):
    def test_launcher_cycles_all_five_games(self) -> None:
        app = ArcadeApp(Config(), dry_run=True)
        labels = []
        for _ in range(5):
            labels.append(app.games[app.menu_idx].short_label)
            app.handle_action("RIGHT")
        self.assertEqual(labels, ["SIMON", "TETRI", "SNAKE", "MASTR", "LOCK"])

    def test_all_games_render_valid_draw_payload(self) -> None:
        app = ArcadeApp(Config(), dry_run=True)
        for i in range(5):
            app.menu_idx = i
            app.handle_action("A")
            self.assertIsNotNone(app.active_game)
            app.step(0.05)
            cmds = app.matrix.to_draw_commands()
            self.assertGreaterEqual(len(cmds), 1)
            self.assertIn("df", cmds[0])
            app.handle_action("MENU")
            self.assertIsNone(app.active_game)

    def test_three_button_modes(self) -> None:
        app = ArcadeApp(Config(), dry_run=True)
        # Simon 3-button mode
        app.menu_idx = 0
        app.handle_action("BTN_MID")
        app.active_game.handle_input("BTN_LEFT")
        self.assertTrue(app.active_game.mode_3btn)

        # Lockpick 3-button mode
        app.handle_action("MENU")
        app.menu_idx = 4
        app.handle_action("BTN_MID")
        before = app.active_game.current
        app.active_game.handle_input("BTN_RIGHT")
        self.assertEqual(app.active_game.current, before ^ 0x01)


if __name__ == "__main__":
    unittest.main()
