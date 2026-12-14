"""Menus and small drawing helpers for the user interface."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import pygame

from .font import Color, PixelFont, default_font

_OVERLAYS: dict[tuple, pygame.Surface] = {}


def shade(surface: pygame.Surface, color: Color = (0, 0, 0), alpha: int = 150) -> None:
    """Tint the whole ``surface`` with a translucent colour (to dim a paused game, for example)."""
    key = (surface.get_size(), tuple(pygame.Color(color)), alpha)
    overlay = _OVERLAYS.get(key)
    if overlay is None:
        if len(_OVERLAYS) >= 8:
            _OVERLAYS.clear()
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((*key[1][:3], alpha))
        _OVERLAYS[key] = overlay
    surface.blit(overlay, (0, 0))


def draw_box(
    surface: pygame.Surface,
    rect: pygame.Rect | tuple[int, int, int, int],
    fill: Color | None = None,
    border: Color | None = None,
    width: int = 1,
) -> None:
    """A filled and/or outlined rectangle."""
    if fill is not None:
        pygame.draw.rect(surface, fill, rect)
    if border is not None:
        pygame.draw.rect(surface, border, rect, width)


class Menu:
    """A vertical list of options controlled with the keyboard or the mouse.

    ``update`` returns the index the player chose during this step, or ``None``::

        menu = Menu(["START", "OPTIONS", "QUIT"], selected_color=YELLOW, on_move=blip)
        choice = menu.update(game.input, center_x, 120, align="center")
        menu.draw(game.canvas, center_x, 120, align="center")
    """

    def __init__(
        self,
        items: Sequence[str],
        font: PixelFont | None = None,
        *,
        color: Color = (255, 255, 255),
        selected_color: Color = (255, 220, 96),
        disabled_color: Color = (110, 110, 120),
        scale: int = 1,
        gap: int = 4,
        wrap: bool = True,
        shadow: Color | None = None,
        cursor: str | None = ">",
        on_move: Callable[[], None] | None = None,
    ) -> None:
        self.font = font or default_font()
        self.items = list(items)
        self.disabled: set[int] = set()
        self.color = color
        self.selected_color = selected_color
        self.disabled_color = disabled_color
        self.scale = scale
        self.gap = gap
        self.wrap = wrap
        self.shadow = shadow
        self.cursor = cursor
        self.on_move = on_move
        self.index = 0
        self._rects: list[pygame.Rect] = []

    @property
    def step(self) -> int:
        """Vertical distance between two items, in pixels."""
        return (self.font.line_height + self.gap) * self.scale

    def set_items(self, items: Sequence[str], index: int = 0) -> None:
        self.items = list(items)
        self.disabled.clear()
        self.index = index
        if self.items and not self._selectable(self.index):
            self.move(1)

    def move(self, delta: int) -> None:
        """Move the selection by ``delta`` items, skipping disabled ones."""
        count = len(self.items)
        if count == 0 or all(i in self.disabled for i in range(count)):
            return
        index = self.index
        for _ in range(count):
            index += delta
            if self.wrap:
                index %= count
            else:
                index = max(0, min(count - 1, index))
            if self._selectable(index):
                break
        if index != self.index:
            self.index = index
            if self.on_move is not None:
                self.on_move()

    def update(
        self,
        input,
        x: float,
        y: float,
        align: str = "left",
        up: str = "up",
        down: str = "down",
        select: str = "select",
    ) -> int | None:
        """Read the input for one step; returns the chosen index or ``None``.

        ``x``/``y``/``align`` must be the same values that are passed to :meth:`draw`
        so mouse positions match what is on screen.
        """
        if input.pressed(up):
            self.move(-1)
        if input.pressed(down):
            self.move(1)
        if input.pressed(select) and self._selectable(self.index):
            return self.index

        pointer = input.pointer
        for i, rect in enumerate(self._rects):
            if rect.collidepoint(pointer) and self._selectable(i):
                if i != self.index:
                    self.index = i
                    if self.on_move is not None:
                        self.on_move()
                if input.pointer_pressed:
                    return i
        return None

    def draw(self, surface: pygame.Surface, x: float, y: float, align: str = "left") -> None:
        """Draw the items and remember where they are for mouse hit-testing."""
        self._rects = []
        for i, item in enumerate(self.items):
            color = self.disabled_color if i in self.disabled else self.selected_color if i == self.index else self.color
            top = round(y + i * self.step)
            rect = self.font.draw(surface, item, (x, top), color, self.scale, align, self.shadow)
            if i == self.index and self.cursor:
                left = rect.left - (self.font.WIDTH + self.font.SPACING) * self.scale * 2
                self.font.draw(surface, self.cursor, (left, top), self.selected_color, self.scale, "left", self.shadow)
            self._rects.append(rect.inflate(12 * self.scale, self.gap * self.scale))

    def _selectable(self, index: int) -> bool:
        return 0 <= index < len(self.items) and index not in self.disabled
