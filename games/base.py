from __future__ import annotations

from abc import ABC, abstractmethod
from awtrix.matrix import Matrix32x8


class Game(ABC):
    name: str = "GAME"
    short_label: str = "GAME"
    icon_color: str = "#ffffff"
    supports_3_button: bool = False

    def __init__(self) -> None:
        self.pending_rtttl: str | None = None

    def pop_sound(self) -> str | None:
        s = self.pending_rtttl
        self.pending_rtttl = None
        return s

    @abstractmethod
    def reset(self) -> None:
        ...

    @abstractmethod
    def handle_input(self, action: str) -> None:
        ...

    def update(self, dt: float) -> None:
        pass

    @abstractmethod
    def render(self, m: Matrix32x8) -> None:
        ...
