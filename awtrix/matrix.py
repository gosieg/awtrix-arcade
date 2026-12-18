from __future__ import annotations

FONT_3X5: dict[str, list[int]] = {
    "0": [0b111, 0b101, 0b101, 0b101, 0b111],
    "1": [0b010, 0b110, 0b010, 0b010, 0b111],
    "2": [0b111, 0b001, 0b111, 0b100, 0b111],
    "3": [0b111, 0b001, 0b111, 0b001, 0b111],
    "4": [0b101, 0b101, 0b111, 0b001, 0b001],
    "5": [0b111, 0b100, 0b111, 0b001, 0b111],
    "6": [0b111, 0b100, 0b111, 0b101, 0b111],
    "7": [0b111, 0b001, 0b001, 0b010, 0b010],
    "8": [0b111, 0b101, 0b111, 0b101, 0b111],
    "9": [0b111, 0b101, 0b111, 0b001, 0b111],
    "A": [0b010, 0b101, 0b111, 0b101, 0b101],
    "B": [0b110, 0b101, 0b110, 0b101, 0b110],
    "C": [0b111, 0b100, 0b100, 0b100, 0b111],
    "D": [0b110, 0b101, 0b101, 0b101, 0b110],
    "E": [0b111, 0b100, 0b110, 0b100, 0b111],
    "F": [0b111, 0b100, 0b110, 0b100, 0b100],
    "G": [0b111, 0b100, 0b101, 0b101, 0b111],
    "H": [0b101, 0b101, 0b111, 0b101, 0b101],
    "I": [0b111, 0b010, 0b010, 0b010, 0b111],
    "K": [0b101, 0b101, 0b110, 0b101, 0b101],
    "L": [0b100, 0b100, 0b100, 0b100, 0b111],
    "M": [0b101, 0b111, 0b111, 0b101, 0b101],
    "N": [0b111, 0b101, 0b101, 0b101, 0b101],
    "O": [0b111, 0b101, 0b101, 0b101, 0b111],
    "P": [0b111, 0b101, 0b111, 0b100, 0b100],
    "R": [0b110, 0b101, 0b110, 0b101, 0b101],
    "S": [0b111, 0b100, 0b111, 0b001, 0b111],
    "T": [0b111, 0b010, 0b010, 0b010, 0b010],
    "U": [0b101, 0b101, 0b101, 0b101, 0b111],
    "V": [0b101, 0b101, 0b101, 0b101, 0b010],
    "W": [0b101, 0b101, 0b111, 0b111, 0b101],
    "X": [0b101, 0b101, 0b010, 0b101, 0b101],
    "Y": [0b101, 0b101, 0b010, 0b010, 0b010],
    "/": [0b001, 0b001, 0b010, 0b100, 0b100],
    "-": [0b000, 0b000, 0b111, 0b000, 0b000],
    "!": [0b010, 0b010, 0b010, 0b000, 0b010],
    " ": [0b000, 0b000, 0b000, 0b000, 0b000],
}

OFF = "#000000"


class Matrix32x8:
    WIDTH = 32
    HEIGHT = 8

    def __init__(self) -> None:
        self.grid: list[list[str]] = [[OFF] * self.WIDTH for _ in range(self.HEIGHT)]

    def clear(self, color: str = OFF) -> None:
        for y in range(self.HEIGHT):
            row = self.grid[y]
            for x in range(self.WIDTH):
                row[x] = color

    def set_px(self, x: int, y: int, color: str) -> None:
        if 0 <= x < self.WIDTH and 0 <= y < self.HEIGHT:
            self.grid[y][x] = color

    def fill_rect(self, x: int, y: int, w: int, h: int, color: str) -> None:
        for py in range(y, y + h):
            for px in range(x, x + w):
                self.set_px(px, py, color)

    def draw_char(self, x: int, y: int, ch: str, color: str) -> None:
        glyph = FONT_3X5.get(ch.upper(), FONT_3X5[" "])
        for row in range(5):
            bits = glyph[row]
            for col in range(3):
                if bits & (1 << (2 - col)):
                    self.set_px(x + col, y + row, color)

    def draw_text(self, x: int, y: int, text: str, color: str) -> None:
        cx = x
        for ch in text:
            self.draw_char(cx, y, ch, color)
            cx += 4

    def snapshot(self) -> tuple[tuple[str, ...], ...]:
        return tuple(tuple(row) for row in self.grid)

    def to_draw_commands(self) -> list[dict]:
        """Serialize as compact AWTRIX 3 draw commands (black fill + lit pixels)."""
        cmds: list[dict] = [{"df": [0, 0, self.WIDTH, self.HEIGHT, OFF]}]
        for y in range(self.HEIGHT):
            for x in range(self.WIDTH):
                c = self.grid[y][x]
                if c != OFF:
                    cmds.append({"px": [x, y, c]})
        return cmds

    def to_ansi(self) -> str:
        """Render 32x8 matrix as ANSI 24-bit colored blocks for terminal testing."""
        lines = []
        for y in range(self.HEIGHT):
            parts = []
            for x in range(self.WIDTH):
                h = self.grid[y][x].lstrip("#")
                r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
                parts.append(f"\x1b[48;2;{r};{g};{b}m  \x1b[0m")
            lines.append("".join(parts))
        return "\n".join(lines)
