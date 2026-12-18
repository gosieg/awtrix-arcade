from __future__ import annotations

import queue
import threading
import time

try:
    import evdev
    from evdev import ecodes
    HAS_EVDEV = True
except ImportError:
    evdev = None  # type: ignore
    ecodes = None  # type: ignore
    HAS_EVDEV = False


class EvdevInputReader:
    """Reads 8BitDo gamepad or Flirc/USB keyboard events on Linux/Raspberry Pi."""

    def __init__(self, input_queue: queue.Queue[str], match_terms: str) -> None:
        self.input_queue = input_queue
        self.terms = [t.strip().lower() for t in match_terms.split(",") if t.strip()]
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if not HAS_EVDEV:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _find_devices(self) -> list:
        found = []
        for path in evdev.list_devices():
            dev = evdev.InputDevice(path)
            name = dev.name.lower()
            if any(term in name for term in self.terms):
                found.append(dev)
        return found

    def _run(self) -> None:
        import selectors

        while not self._stop.is_set():
            devices = self._find_devices()
            if not devices:
                time.sleep(2.0)
                continue

            sel = selectors.DefaultSelector()
            for dev in devices:
                sel.register(dev, selectors.EVENT_READ)

            try:
                while not self._stop.is_set():
                    for key, _ in sel.select(timeout=0.5):
                        dev = key.fileobj
                        for event in dev.read():
                            self._handle_event(event)
            except OSError:
                # Controller disconnected; retry discovery
                time.sleep(1.0)
            finally:
                sel.close()

    def _handle_event(self, event) -> None:
        if event.type == ecodes.EV_KEY and event.value == 1:
            key_map = {
                ecodes.KEY_UP: "UP",
                ecodes.KEY_DOWN: "DOWN",
                ecodes.KEY_LEFT: "LEFT",
                ecodes.KEY_RIGHT: "RIGHT",
                ecodes.KEY_ENTER: "A",
                ecodes.KEY_SPACE: "A",
                ecodes.BTN_SOUTH: "A",   # B on Nintendo / A on Xbox layout
                ecodes.BTN_EAST: "A",    # A on 8BitDo Nintendo layout
                ecodes.BTN_WEST: "B",
                ecodes.BTN_NORTH: "B",
                ecodes.KEY_ESC: "B",
                ecodes.KEY_BACKSPACE: "B",
                ecodes.BTN_START: "MENU",
                ecodes.BTN_SELECT: "MENU",
                ecodes.KEY_M: "MENU",
            }
            action = key_map.get(event.code)
            if action:
                self.input_queue.put(action)
        elif event.type == ecodes.EV_ABS:
            if event.code == ecodes.ABS_HAT0X:
                if event.value == -1:
                    self.input_queue.put("LEFT")
                elif event.value == 1:
                    self.input_queue.put("RIGHT")
            elif event.code == ecodes.ABS_HAT0Y:
                if event.value == -1:
                    self.input_queue.put("UP")
                elif event.value == 1:
                    self.input_queue.put("DOWN")
