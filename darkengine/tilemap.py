"""Tile maps built from ASCII text.

A level is a list of equal-length strings; every character is looked up in a
*legend* that says what the tile is, or in *markers* that turn the character
into a spawn point for the game (player start, coins, enemies...).

Example::

    level = TileMap(
        [
            "..........",
            "..o...o..F",
            "######..##",
        ],
        legend={"#": ground, "F": flag},
        markers={"o": "coin"},
    )

``'.'`` and spaces are always empty. ``TileMap`` satisfies the
:class:`darkengine.physics.TileCollider` protocol, so it plugs straight into
:class:`darkengine.physics.World`.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import floor
from typing import Iterator, Mapping, Sequence

import pygame

from .physics import Rect

EMPTY = ". "


@dataclass(frozen=True)
class Marker:
    """A spawn point found in the map: ``kind`` plus the tile column and row."""

    kind: str
    tx: int
    ty: int


@dataclass(frozen=True)
class Tile:
    """One kind of tile.

    ``hazard`` is an optional damage box ``(x, y, w, h)`` relative to the tile,
    usually smaller than the tile so spikes feel fair. ``frames`` holds one or
    more images; with several, the tile is animated at ``fps`` frames per second.
    """

    name: str
    solid: bool = False
    one_way: bool = False
    hazard: tuple[float, float, float, float] | None = None
    frames: tuple[pygame.Surface, ...] = ()
    fps: float = 0.0

    def image(self, time: float = 0.0) -> pygame.Surface | None:
        """The image to show at world time ``time`` (``None`` for invisible tiles)."""
        if not self.frames:
            return None
        if len(self.frames) == 1 or self.fps <= 0.0:
            return self.frames[0]
        return self.frames[int(time * self.fps) % len(self.frames)]

    def hazard_at(self, tx: int, ty: int, tile_size: int) -> Rect | None:
        """The damage box of this tile placed at column ``tx``, row ``ty``."""
        if self.hazard is None:
            return None
        hx, hy, hw, hh = self.hazard
        return Rect(tx * tile_size + hx, ty * tile_size + hy, hw, hh)


class TileMap:
    """A grid of tiles with collision queries and drawing."""

    def __init__(
        self,
        rows: Sequence[str],
        legend: Mapping[str, Tile] | None = None,
        markers: Mapping[str, str] | None = None,
        tile_size: int = 16,
    ) -> None:
        if not rows:
            raise ValueError("tile map needs at least one row")
        width = len(rows[0])
        if any(len(row) != width for row in rows):
            raise ValueError("all tile map rows must have the same length")
        if tile_size <= 0:
            raise ValueError("tile_size must be positive")

        legend = legend or {}
        markers = markers or {}
        if set(legend) & set(markers):
            raise ValueError("a character cannot be both a tile and a marker")

        self.rows: tuple[str, ...] = tuple(rows)
        self.tile_size = tile_size
        self.markers: list[Marker] = []
        self._grid: list[list[Tile | None]] = []
        for ty, row in enumerate(rows):
            line: list[Tile | None] = []
            for tx, char in enumerate(row):
                if char in legend:
                    line.append(legend[char])
                elif char in markers:
                    line.append(None)
                    self.markers.append(Marker(markers[char], tx, ty))
                elif char in EMPTY:
                    line.append(None)
                else:
                    raise ValueError(f"unknown character {char!r} at column {tx}, row {ty}")
            self._grid.append(line)

    # ------------------------------------------------------------- properties

    @property
    def width(self) -> int:
        """Map width in tiles."""
        return len(self.rows[0])

    @property
    def height(self) -> int:
        """Map height in tiles."""
        return len(self.rows)

    @property
    def pixel_width(self) -> int:
        return self.width * self.tile_size

    @property
    def pixel_height(self) -> int:
        return self.height * self.tile_size

    # ---------------------------------------------------------------- queries

    def tile_at(self, tx: int, ty: int) -> Tile | None:
        """The tile at a column/row, or ``None`` for empty cells and anything outside."""
        if 0 <= tx < self.width and 0 <= ty < self.height:
            return self._grid[ty][tx]
        return None

    def is_solid(self, tx: int, ty: int) -> bool:
        """Everything left or right of the map is a wall; the top and bottom are open."""
        if tx < 0 or tx >= self.width:
            return True
        tile = self.tile_at(tx, ty)
        return tile is not None and tile.solid

    def is_oneway(self, tx: int, ty: int) -> bool:
        tile = self.tile_at(tx, ty)
        return tile is not None and tile.one_way

    def tiles(self) -> Iterator[tuple[int, int, Tile]]:
        """``(tx, ty, tile)`` for every non-empty cell."""
        for ty, line in enumerate(self._grid):
            for tx, tile in enumerate(line):
                if tile is not None:
                    yield tx, ty, tile

    def markers_of(self, kind: str) -> list[Marker]:
        return [marker for marker in self.markers if marker.kind == kind]

    def hazards_in(self, area: Rect) -> Iterator[Rect]:
        """Damage boxes of hazardous tiles that intersect ``area``.

        ``area`` may hold float coordinates (bodies carried by platforms drift
        off the integer grid); the scan is done on the integer tile grid and
        the returned boxes are exact.
        """
        size = self.tile_size
        for ty in range(floor(area.y / size) - 1, floor((area.y + area.h) / size) + 2):
            for tx in range(floor(area.x / size) - 1, floor((area.x + area.w) / size) + 2):
                tile = self.tile_at(tx, ty)
                if tile is None or tile.hazard is None:
                    continue
                box = tile.hazard_at(tx, ty, size)
                if box.overlaps(area):
                    yield box

    # ------------------------------------------------------------- operations

    def set_tile(self, tx: int, ty: int, tile: Tile | None) -> None:
        """Replace a tile (open a door, remove a block...). ``rows`` is left unchanged."""
        if not (0 <= tx < self.width and 0 <= ty < self.height):
            raise IndexError(f"tile ({tx}, {ty}) is outside the map")
        self._grid[ty][tx] = tile

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0), time: float = 0.0) -> None:
        """Blit the tiles visible on ``surface``, scrolled by ``offset`` (the camera)."""
        ox, oy = offset
        size = self.tile_size
        view_w, view_h = surface.get_size()
        for ty in range(max(0, oy // size), min(self.height, (oy + view_h) // size + 1)):
            for tx in range(max(0, ox // size), min(self.width, (ox + view_w) // size + 1)):
                tile = self._grid[ty][tx]
                if tile is None:
                    continue
                image = tile.image(time)
                if image is not None:
                    surface.blit(image, (tx * size - ox, ty * size - oy))
