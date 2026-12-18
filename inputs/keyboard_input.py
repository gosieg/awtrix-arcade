from __future__ import annotations

import queue
import select
import sys
import threading

try:
    import termios
    import tty
    HAS_TTY = True
except ImportError:
    termios = None  # type: ignore
    tty = None  # type: ignore
    HAS_TTY = False


class StdinKeyboardReader:
    """Reads arrow keys, Enter/Space (A), Esc/B (B), and M (MENU) from a terminal."""

    def __init__(self, input_queue: queue.Queue[str]) -> None:
        self.input_queue = input_queue
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._old_attrs = None

    def start(self) -> None:
        if not HAS_TTY or not sys.stdin.isatty():
            return
        self._old_attrs = termios.tcgetattr(sys.stdin.fileno())
        tty.setcbreak(sys.stdin.fileno())
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._old_attrs is not None and HAS_TTY:
            try:
                termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self._old_attrs)
            except Exception:
                pass

    def _run(self) -> None:
        fd = sys.stdin.fileno()
        while not self._stop.is_set():
            ready, _, _ = select.select([fd], [], [], 0.1)
            if not ready:
                continue
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                # Check for ANSI arrow sequence
                more, _, _ = select.select([fd], [], [], 0.02)
                if more:
                    ch2 = sys.stdin.read(1)
                    if ch2 == "[":
                        ch3 = sys.stdin.read(1)
                        arrow = {"A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT"}.get(ch3)
                        if arrow:
                            self.input_queue.put(arrow)
                            continue
                self.input_queue.put("B")
            elif ch in ("\r", "\n", " ", "a", "A"):
                self.input_queue.put("A")
            elif ch in ("b", "B", "\x7f"):
                self.input_queue.put("B")
            elif ch in ("m", "M"):
                self.input_queue.put("MENU")
            elif ch in ("q", "Q"):
                self.input_queue.put("EXIT")
            elif ch in ("w", "W"):
                self.input_queue.put("UP")
            elif ch in ("s", "S"):
                self.input_queue.put("DOWN")
            elif ch in ("d", "D"):
                self.input_queue.put("RIGHT")
