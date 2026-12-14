"""Images and animations.

``pixel_art`` turns text into a picture: every character is one pixel and the
palette says which colour it gets. Games keep all their art as readable text
instead of binary files::

    heart = pixel_art(
        [
            ".RR..RR.",
            "RRRRRRRR",
            "RRRRRRRR",
            ".RRRRRR.",
            "..RRRR..",
            "...RR...",
        ],
        {"R": (220, 40, 60)},
    )

:class:`Animation` plays a list of such images at a fixed frame rate.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import pygame

Color = tuple[int, int, int] | tuple[int, int, int, int] | str

TRANSPARENT = ". "


def pixel_art(rows: Sequence[str], palette: Mapping[str, Color | None]) -> pygame.Surface:
    """Build an image from text rows.

    ``'.'`` and spaces are transparent; every other character must be in
    ``palette`` (a character mapped to ``None`` is transparent too).
    """
    if not rows:
        raise ValueError("pixel art needs at least one row")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("all pixel art rows must have the same length")

    surface = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
    colors = {char: None if color is None else pygame.Color(color) for char, color in palette.items()}
    pixels = pygame.PixelArray(surface)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in TRANSPARENT:
                continue
            try:
                color = colors[char]
            except KeyError:
                pixels.close()
                raise ValueError(f"unknown palette character {char!r} at column {x}, row {y}") from None
            if color is not None:
                pixels[x, y] = color
    pixels.close()
    return _display_ready(surface)


def pixel_art_frames(
    rows: Sequence[str], palette: Mapping[str, Color | None], frame_width: int
) -> list[pygame.Surface]:
    """Like :func:`pixel_art`, but the text holds several frames side by side.

    The picture is cut into ``frame_width``-wide columns, left to right.
    """
    sheet = pixel_art(rows, palette)
    if frame_width <= 0 or sheet.get_width() % frame_width:
        pixels_wide = sheet.get_width()
        raise ValueError(f"picture is {pixels_wide}px wide, not a multiple of {frame_width}")
    height = sheet.get_height()
    return [sheet.subsurface(pygame.Rect(x, 0, frame_width, height)).copy()
            for x in range(0, sheet.get_width(), frame_width)]


def flip(surface: pygame.Surface, horizontal: bool = False, vertical: bool = False) -> pygame.Surface:
    """A mirrored copy of ``surface``."""
    return pygame.transform.flip(surface, horizontal, vertical)


def scale(surface: pygame.Surface, factor: int) -> pygame.Surface:
    """A copy enlarged ``factor`` times with crisp, unsmoothed pixels."""
    if factor < 1:
        raise ValueError("factor must be at least 1")
    if factor == 1:
        return surface.copy()
    return pygame.transform.scale(surface, (surface.get_width() * factor, surface.get_height() * factor))


def recolor(surface: pygame.Surface, mapping: Mapping) -> pygame.Surface:
    """A copy where pixels of one colour are swapped for another."""
    result = surface.copy()
    swap = {tuple(pygame.Color(old)): pygame.Color(new) for old, new in mapping.items()}
    pixels = pygame.PixelArray(result)
    width, height = result.get_size()
    for y in range(height):
        for x in range(width):
            color = tuple(surface.get_at((x, y)))
            if color in swap:
                pixels[x, y] = swap[color]
    pixels.close()
    return result


def _display_ready(surface: pygame.Surface) -> pygame.Surface:
    """Convert to the display's pixel format for fast blitting, if a window exists."""
    if pygame.display.get_init() and pygame.display.get_surface() is not None:
        return surface.convert_alpha()
    return surface


class Animation:
    """Steps through a list of frames at ``fps`` frames per second."""

    def __init__(self, frames: Sequence[pygame.Surface], fps: float, loop: bool = True) -> None:
        if not frames:
            raise ValueError("an animation needs at least one frame")
        if fps <= 0.0:
            raise ValueError("fps must be positive")
        self.frames = list(frames)
        self.fps = fps
        self.loop = loop
        self.time = 0.0

    def __len__(self) -> int:
        return len(self.frames)

    def update(self, dt: float) -> None:
        self.time += dt

    def reset(self) -> None:
        self.time = 0.0

    @property
    def index(self) -> int:
        """The frame shown right now (the last one once a non-looping animation ends)."""
        index = int(self.time * self.fps)
        return index % len(self.frames) if self.loop else min(index, len(self.frames) - 1)

    @property
    def frame(self) -> pygame.Surface:
        return self.frames[self.index]

    @property
    def done(self) -> bool:
        """True when a non-looping animation has played through."""
        return not self.loop and int(self.time * self.fps) >= len(self.frames)
