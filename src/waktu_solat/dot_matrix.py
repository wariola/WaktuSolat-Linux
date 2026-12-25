"""5x7 dot-matrix clock glyph definitions and Cairo renderer matching `DotMatrixClockRenderer.kt`."""

from __future__ import annotations

import math

ROWS = 7
CHAR_GAP = 1

_SPACE_GLYPH = (
    "..",
    "..",
    "..",
    "..",
    "..",
    "..",
    "..",
)

_GLYPHS: dict[str, tuple[str, ...]] = {
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".###.", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    ":": ("..", "..", ".#", "..", ".#", "..", ".."),
    ".": ("..", "..", "..", "..", "..", "..", ".#"),
    "-": ("....", "....", "....", "####", "....", "....", "...."),
    " ": _SPACE_GLYPH,
}


def glyph_for(ch: str) -> tuple[str, ...]:
    if not ch:
        return _SPACE_GLYPH
    return _GLYPHS.get(ch[0].upper(), _SPACE_GLYPH)


def measure_columns(text: str) -> int:
    if not text:
        return 1
    total = 0
    last = len(text) - 1
    for idx, ch in enumerate(text):
        total += len(glyph_for(ch)[0])
        if idx < last:
            total += CHAR_GAP
    return max(1, total)


def hex_to_rgba(color: str) -> tuple[float, float, float, float]:
    c = color.strip()
    if c.startswith("rgba(") and c.endswith(")"):
        parts = [p.strip() for p in c[5:-1].split(",")]
        return (
            float(parts[0]) / 255.0,
            float(parts[1]) / 255.0,
            float(parts[2]) / 255.0,
            float(parts[3]),
        )
    if c.startswith("rgb(") and c.endswith(")"):
        parts = [p.strip() for p in c[4:-1].split(",")]
        return (
            float(parts[0]) / 255.0,
            float(parts[1]) / 255.0,
            float(parts[2]) / 255.0,
            1.0,
        )
    h = c.lstrip("#")
    if len(h) == 6:
        return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, 1.0)
    if len(h) == 8:
        # Android ARGB
        return (
            int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0,
            int(h[6:8], 16) / 255.0,
            int(h[0:2], 16) / 255.0,
        )
    return (1.0, 1.0, 1.0, 1.0)


def draw_dot_matrix_cairo(
    cr,
    text: str,
    color: str,
    width: float,
    height: float,
    align: str = "left",
) -> None:
    cols = measure_columns(text)
    if cols <= 0 or width <= 0 or height <= 0:
        return

    cell = min(width / cols, height / ROWS)
    if cell <= 0:
        return
    draw_w = cols * cell
    draw_h = ROWS * cell
    if align == "center":
        ox = (width - draw_w) / 2.0
    elif align == "right":
        ox = width - draw_w
    else:
        ox = 0.0
    oy = (height - draw_h) / 2.0

    radius = cell * 0.40
    r, g, b, a = hex_to_rgba(color)
    cr.set_source_rgba(r, g, b, a)

    x_col = 0
    for idx, ch in enumerate(text.upper()):
        glyph = glyph_for(ch)
        gw = len(glyph[0])
        for row_idx, row_bits in enumerate(glyph):
            for col_idx, bit in enumerate(row_bits):
                if bit == "#":
                    cx = ox + (x_col + col_idx + 0.5) * cell
                    cy = oy + (row_idx + 0.5) * cell
                    cr.new_sub_path()
                    cr.arc(cx, cy, radius, 0.0, 2.0 * math.pi)
        x_col += gw + (CHAR_GAP if idx < len(text) - 1 else 0)
    cr.fill()


def create_dot_matrix_widget(height_px: int = 28, align: str = "left"):
    """Creates a GTK4 DrawingArea displaying the Umar Pasha 5x7 dot-matrix clock."""
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    class DotMatrixClockWidget(Gtk.DrawingArea):
        def __init__(self) -> None:
            super().__init__()
            self._text = "--:--"
            self._color = "#FFFFFF"
            self._height_px = height_px
            self._align = align
            self.set_content_height(height_px)
            self.set_content_width(max(40, int((measure_columns(self._text) / ROWS) * height_px)))
            self.set_draw_func(self._on_draw)

        def set_clock(self, text: str, color: str, height_override: int | None = None) -> None:
            self._text = text or "--:--"
            self._color = color
            if height_override is not None:
                self._height_px = height_override
            w = max(24, int(math.ceil((measure_columns(self._text) / ROWS) * self._height_px)))
            self.set_content_width(w)
            self.set_content_height(self._height_px)
            self.update_property([Gtk.AccessibleProperty.LABEL], [self._text])
            self.queue_draw()

        def _on_draw(self, _area, cr, width: int, height: int) -> None:
            draw_dot_matrix_cairo(cr, self._text, self._color, float(width), float(height), self._align)

    return DotMatrixClockWidget()
