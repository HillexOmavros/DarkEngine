"""A 5x7 pixel font drawn from text, with Latin and Cyrillic letters.

Because the glyphs are plain strings there are no font files to ship and the
text stays razor sharp at any integer scale. The font has capitals only:
lower-case letters are drawn as capitals.

Typical use::

    from darkengine.font import draw_text, text_width

    draw_text(screen, "HELLO", (160, 20), WHITE, scale=2, align="center")
    draw_text(screen, "ПРИВЕТ", (160, 40), WHITE, shadow=BLACK)
"""

from __future__ import annotations

from collections.abc import Mapping

import pygame

Color = tuple[int, int, int] | tuple[int, int, int, int] | str

#: Every glyph is 5 columns by 7 rows; ``#`` is a lit pixel, ``.`` is empty.
GLYPHS: dict[str, str] = {
    # Latin
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .###.",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    # Cyrillic
    "А": ".###. #...# #...# ##### #...# #...# #...#",
    "Б": "##### #.... #.... ####. #...# #...# ####.",
    "В": "####. #...# #...# ####. #...# #...# ####.",
    "Г": "##### #.... #.... #.... #.... #.... #....",
    "Д": ".###. #...# #...# #...# #...# ##### #...#",
    "Е": "##### #.... #.... ####. #.... #.... #####",
    "Ж": "#.#.# .#.#. ..#.. .###. ..#.. .#.#. #.#.#",
    "З": "##### ...#. ..#.. ...#. ....# #...# .###.",
    "И": "#...# #...# #..## #.#.# ##..# #...# #...#",
    "Й": ".#.#. ..... #...# #..## #.#.# ##..# #...#",
    "К": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "Л": "..### .#..# .#..# #...# #...# #...# #...#",
    "М": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "Н": "#...# #...# #...# ##### #...# #...# #...#",
    "О": ".###. #...# #...# #...# #...# #...# .###.",
    "П": "##### #...# #...# #...# #...# #...# #...#",
    "Р": "####. #...# #...# ####. #.... #.... #....",
    "С": ".###. #...# #.... #.... #.... #...# .###.",
    "Т": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "У": "#...# #...# #...# .#### ....# #...# .###.",
    "Ф": "..#.. .###. #.#.# #.#.# #.#.# .###. ..#..",
    "Х": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Ц": "#...# #...# #...# #...# #...# ##### ....#",
    "Ч": "#...# #...# #...# .#### ....# ....# ....#",
    "Ш": "#...# #...# #...# #...# #...# #...# #####",
    "Щ": "#...# #...# #...# #...# #...# ##### ....#",
    "Ъ": "###.. .#... .#... .###. .#..# .#..# .###.",
    "Ы": "#...# #...# #...# ##..# #.#.# #.#.# ##..#",
    "Ь": "#.... #.... #.... ####. #...# #...# ####.",
    "Э": ".###. #...# ....# ..### ....# #...# .###.",
    "Ю": "#..#. #.#.# #.#.# ###.# #.#.# #.#.# #..#.",
    "Я": ".#### #...# #...# .#### ..#.# .#..# #...#",
    "Ё": ".#.#. ..... ##### #.... ####. #.... #####",
    # Digits
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": "##### ...#. ..#.. ...#. ....# #...# .###.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": "..##. .#... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ...#. .##..",
    # Punctuation and symbols
    " ": "..... ..... ..... ..... ..... ..... .....",
    ".": "..... ..... ..... ..... ..... .##.. .##..",
    ",": "..... ..... ..... ..... .##.. ..#.. .#...",
    ":": "..... .##.. .##.. ..... .##.. .##.. .....",
    ";": "..... .##.. .##.. ..... .##.. ..#.. .#...",
    "!": "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "'": "..#.. ..#.. ..... ..... ..... ..... .....",
    '"': ".#.#. .#.#. ..... ..... ..... ..... .....",
    "-": "..... ..... ..... ##### ..... ..... .....",
    "_": "..... ..... ..... ..... ..... ..... #####",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "*": "..... #.#.# .###. ##### .###. #.#.# .....",
    "/": "....# ....# ...#. ..#.. .#... #.... #....",
    "\\": "#.... #.... .#... ..#.. ...#. ....# ....#",
    "(": "..##. .#... #.... #.... #.... .#... ..##.",
    ")": ".##.. ...#. ....# ....# ....# ...#. .##..",
    "[": ".###. .#... .#... .#... .#... .#... .###.",
    "]": "###.. ..#.. ..#.. ..#.. ..#.. ..#.. ###..",
    "<": "...#. ..#.. .#... #.... .#... ..#.. ...#.",
    ">": ".#... ..#.. ...#. ....# ...#. ..#.. .#...",
    "=": "..... ..... ##### ..... ##### ..... .....",
    "#": ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    "%": "##..# ##.#. ...#. ..#.. .#... #.##. #..##",
    "&": ".##.. #..#. #.#.. .#... #.#.# #..#. .##.#",
    "@": ".###. #...# #.### #.#.# #.### #.... .###.",
    "|": "..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "~": "..... ..... .#..# #.##. #..#. ..... .....",
    "^": "..#.. .#.#. #...# ..... ..... ..... .....",
    "$": "..#.. .#### #.#.. .###. ..#.# ####. ..#..",
    # Extras: a heart, arrows, a bullet and a multiply sign
    "\u2665": ".#.#. ##### ##### .###. ..#.. ..... .....",
    "\u2190": "..... ..#.. .#... ##### .#... ..#.. .....",
    "\u2192": "..... ..#.. ...#. ##### ...#. ..#.. .....",
    "\u2191": "..#.. .###. #.#.# ..#.. ..#.. ..#.. .....",
    "\u2193": "..... ..#.. ..#.. #.#.# .###. ..#.. .....",
    "\u2022": "..... ..... ..#.. .###. ..#.. ..... .....",
    "\u00d7": "..... #...# .#.#. ..#.. .#.#. #...# .....",
}

#: How many glyph images / rendered strings to keep before the cache is emptied.
CACHE_LIMIT = 1024


def _rgba(color: Color) -> tuple[int, int, int, int]:
    c = pygame.Color(color)
    return c.r, c.g, c.b, c.a


class PixelFont:
    """Renders text with the glyphs above. Results are cached per string and colour."""

    WIDTH = 5
    HEIGHT = 7
    SPACING = 1

    def __init__(self, glyphs: Mapping[str, str] = GLYPHS, fallback: str = "?") -> None:
        self._glyphs: dict[str, tuple[str, ...]] = {}
        for char, picture in glyphs.items():
            rows = tuple(picture.split())
            if len(rows) != self.HEIGHT or any(len(row) != self.WIDTH for row in rows):
                raise ValueError(f"glyph {char!r} must be {self.WIDTH}x{self.HEIGHT}")
            if any(set(row) - {"#", "."} for row in rows):
                raise ValueError(f"glyph {char!r} may only contain '#' and '.'")
            self._glyphs[char.upper()] = rows
        if fallback.upper() not in self._glyphs:
            raise ValueError(f"fallback glyph {fallback!r} is missing")
        self.fallback = fallback.upper()
        self._glyph_cache: dict[tuple[str, tuple[int, int, int, int]], pygame.Surface] = {}
        self._text_cache: dict[tuple, pygame.Surface] = {}

    # ------------------------------------------------------------- measuring

    @property
    def line_height(self) -> int:
        """Distance between the tops of two lines of text, in pixels at scale 1."""
        return self.HEIGHT + self.SPACING

    @property
    def characters(self) -> list[str]:
        """Every character the font can draw."""
        return list(self._glyphs)

    def has(self, char: str) -> bool:
        return char == " " or char.upper() in self._glyphs

    def missing(self, text: str) -> set[str]:
        """Characters of ``text`` the font has no glyph for (spaces and newlines excluded)."""
        return {char for char in text if char not in " \n" and char.upper() not in self._glyphs}

    def width(self, text: str, scale: int = 1) -> int:
        """Width of the longest line of ``text`` in pixels (no trailing spacing)."""
        lines = text.split("\n")
        longest = max(len(line) for line in lines)
        return longest * (self.WIDTH + self.SPACING) * scale - self.SPACING * scale if longest else 0

    # -------------------------------------------------------------- drawing

    def glyph(self, char: str, color: Color) -> pygame.Surface:
        """A single 5x7 image of ``char`` in ``color`` (unknown characters use the fallback)."""
        char = char.upper()
        if char not in self._glyphs:
            char = self.fallback
        rgba = _rgba(color)
        key = (char, rgba)
        image = self._glyph_cache.get(key)
        if image is None:
            image = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
            pixels = pygame.PixelArray(image)
            for y, row in enumerate(self._glyphs[char]):
                for x, lit in enumerate(row):
                    if lit == "#":
                        pixels[x, y] = rgba
            pixels.close()
            self._cache(self._glyph_cache, key, image)
        return image

    def render(self, text: str, color: Color, scale: int = 1, shadow: Color | None = None) -> pygame.Surface:
        """``text`` as an image, one line, left-aligned. ``scale`` must be a whole number."""
        if scale < 1:
            raise ValueError("scale must be at least 1")
        if "\n" in text:
            raise ValueError("render() draws one line; use draw() for multi-line text")
        text = text.upper()
        key = (text, _rgba(color), scale, _rgba(shadow) if shadow is not None else None)
        image = self._text_cache.get(key)
        if image is None:
            image = self._render_line(text, color, scale)
            if shadow is not None:
                drop = self._render_line(text, shadow, scale)
                framed = pygame.Surface((image.get_width() + scale, image.get_height() + scale), pygame.SRCALPHA)
                framed.blit(drop, (scale, scale))
                framed.blit(image, (0, 0))
                image = framed
            self._cache(self._text_cache, key, image)
        return image

    def draw(
        self,
        surface: pygame.Surface,
        text: str,
        pos: tuple[float, float],
        color: Color,
        scale: int = 1,
        align: str = "left",
        shadow: Color | None = None,
    ) -> pygame.Rect:
        """Draw ``text`` (``\\n`` starts a new line) and return the area it covers.

        ``align`` is ``"left"``, ``"center"`` or ``"right"``; for centred and
        right-aligned text ``pos[0]`` is the centre or the right edge.
        """
        if align not in ("left", "center", "right"):
            raise ValueError(f"unknown alignment {align!r}")
        x, y = pos
        step = self.line_height * scale
        pad = scale if shadow is not None else 0
        left, top = round(x), round(y)
        widest = 0
        for number, line in enumerate(text.split("\n")):
            image = self.render(line, color, scale, shadow)
            ink = image.get_width() - pad
            offset = 0 if align == "left" else ink // 2 if align == "center" else ink
            line_top = top + number * step
            surface.blit(image, (left - offset, line_top))
            widest = max(widest, ink)
        height = len(text.split("\n")) * step - self.SPACING * scale
        origin = left - widest if align == "right" else left - widest // 2 if align == "center" else left
        return pygame.Rect(origin, top, widest, height)

    # -------------------------------------------------------------- helpers

    def _render_line(self, text: str, color: Color, scale: int) -> pygame.Surface:
        advance = (self.WIDTH + self.SPACING) * scale
        width = max(1, len(text) * advance - self.SPACING * scale)
        line = pygame.Surface((width, self.HEIGHT * scale), pygame.SRCALPHA)
        x = 0
        for char in text:
            if char != " ":
                picture = self.glyph(char, color)
                if scale != 1:
                    picture = pygame.transform.scale(picture, (self.WIDTH * scale, self.HEIGHT * scale))
                line.blit(picture, (x, 0))
            x += advance
        return line

    @staticmethod
    def _cache(store: dict, key: tuple, value: pygame.Surface) -> None:
        if len(store) >= CACHE_LIMIT:
            store.clear()
        store[key] = value


_default: PixelFont | None = None


def default_font() -> PixelFont:
    """The shared font used by :func:`draw_text` and :func:`text_width`."""
    global _default
    if _default is None:
        _default = PixelFont()
    return _default


def text_width(text: str, scale: int = 1) -> int:
    """Width of ``text`` in pixels when drawn with the default font."""
    return default_font().width(text, scale)


def draw_text(
    surface: pygame.Surface,
    text: str,
    pos: tuple[float, float],
    color: Color,
    scale: int = 1,
    align: str = "left",
    shadow: Color | None = None,
) -> pygame.Rect:
    """Draw ``text`` with the default font. See :meth:`PixelFont.draw`."""
    return default_font().draw(surface, text, pos, color, scale, align, shadow)
