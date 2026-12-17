"""AABB collision against tiles and moving platforms.

This module is pure Python (no pygame) so the physics can be unit tested
without opening a window.

Coordinates are pixels and ``y`` grows downwards. A body never tunnels
through walls: long moves are split into sub-steps of half a tile.

Example::

    world = World(tilemap, solids=[moving_platform])
    body = Body.at(32, 32, 12, 12)

    body.vy += GRAVITY * dt
    world.move(body, dt)
    if body.on_ground:
        body.vy = 0
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil, floor
from typing import Iterator, Protocol

EPS = 1e-6


@dataclass
class Rect:
    """A float rectangle; ``x``/``y`` is the top-left corner."""

    x: float
    y: float
    w: float
    h: float

    @property
    def left(self) -> float:
        return self.x

    @left.setter
    def left(self, value: float) -> None:
        self.x = value

    @property
    def right(self) -> float:
        return self.x + self.w

    @right.setter
    def right(self, value: float) -> None:
        self.x = value - self.w

    @property
    def top(self) -> float:
        return self.y

    @top.setter
    def top(self, value: float) -> None:
        self.y = value

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @bottom.setter
    def bottom(self, value: float) -> None:
        self.y = value - self.h

    @property
    def center_x(self) -> float:
        return self.x + self.w / 2

    @center_x.setter
    def center_x(self, value: float) -> None:
        self.x = value - self.w / 2

    @property
    def center_y(self) -> float:
        return self.y + self.h / 2

    @center_y.setter
    def center_y(self, value: float) -> None:
        self.y = value - self.h / 2

    def overlaps(self, other: Rect) -> bool:
        """True if the two rectangles share any area (touching edges do not count)."""
        return (
            self.x < other.x + other.w
            and self.x + self.w > other.x
            and self.y < other.y + other.h
            and self.y + self.h > other.y
        )

    def contains(self, px: float, py: float) -> bool:
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h

    def copy(self) -> Rect:
        return Rect(self.x, self.y, self.w, self.h)

    def moved(self, dx: float, dy: float) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def as_ints(self) -> tuple[int, int, int, int]:
        """``(x, y, w, h)`` rounded to whole pixels, for drawing."""
        return (round(self.x), round(self.y), round(self.w), round(self.h))


@dataclass
class Body:
    """A moving box. ``on_ground`` and friends are refreshed by :meth:`World.move`."""

    rect: Rect
    vx: float = 0.0
    vy: float = 0.0
    on_ground: bool = False
    on_ceiling: bool = False
    #: ``-1`` if a wall on the left stopped the body, ``1`` for the right, ``0`` otherwise.
    on_wall: int = 0
    #: The platform the body stands on (``None`` when it stands on tiles or flies).
    ground: Solid | None = None
    #: While positive, one-way platforms are ignored (used for "drop through").
    drop_timer: float = 0.0
    #: Set when a solid overlaps the body with no way out, e.g. squeezed by a platform.
    crushed: bool = False
    #: Where the body was at the start of the last :meth:`World.move` (rendering in between).
    prev: Rect | None = None

    @classmethod
    def at(cls, x: float, y: float, w: float, h: float) -> Body:
        return cls(Rect(x, y, w, h))

    def save_prev(self) -> None:
        """Remember the current position as the previous step's, for interpolation."""
        self.prev = self.rect.copy()

    def draw_rect(self, alpha: float = 0.0) -> Rect:
        """The position to draw at: ``alpha`` of the way from the previous step to now.

        The simulation runs at a fixed rate, but displays refresh at their own
        rate; drawing ``lerp(prev, rect, game.alpha)`` instead of the raw
        ``rect`` keeps motion equally smooth on 60, 120 and 144 Hz screens.
        """
        if self.prev is None:
            return self.rect
        previous, current = self.prev, self.rect
        return Rect(
            previous.x + (current.x - previous.x) * alpha,
            previous.y + (current.y - previous.y) * alpha,
            current.w,
            current.h,
        )


class Solid(Protocol):
    """Anything a body can stand on or be blocked by: moving platforms, crates, doors.

    The world reads these attributes every step; ``dx``/``dy`` are how far the
    solid itself moved during the step (used to push and carry bodies).
    """

    rect: Rect
    dx: float
    dy: float
    one_way: bool
    active: bool


class TileCollider(Protocol):
    """What :class:`World` needs to know about a tile map (see :class:`darkengine.tilemap.TileMap`)."""

    tile_size: int

    def is_solid(self, tx: int, ty: int) -> bool: ...

    def is_oneway(self, tx: int, ty: int) -> bool: ...


class World:
    """Collision world: a tile map plus a list of dynamic solids."""

    def __init__(self, tiles: TileCollider, solids: list[Solid] | None = None) -> None:
        self.tiles = tiles
        self.solids: list[Solid] = list(solids) if solids else []

    # ------------------------------------------------------------------ public

    def move(self, body: Body, dt: float) -> None:
        """Move ``body`` by its velocity for ``dt`` seconds, resolving collisions.

        Platforms the body stands on carry it along. Velocity is zeroed on the
        axis that hit something; ``body.ground`` points at the platform that
        was landed on. The position before the move is kept in ``body.prev``
        for rendering in between steps.
        """
        body.save_prev()
        body.on_wall = 0
        body.on_ceiling = False
        body.on_ground = False
        platform = body.ground
        body.ground = None

        if platform is not None and self._is_riding(body, platform):
            if self._carry(body, platform):
                body.ground = platform
        else:
            self._escape_moving_solids(body)

        if body.drop_timer > 0.0:
            body.drop_timer = max(0.0, body.drop_timer - dt)

        wall = self.push_x(body, body.vx * dt)
        if wall:
            body.on_wall = wall
            body.vx = 0.0

        hit = self.push_y(body, body.vy * dt)
        if hit > 0:
            body.on_ground = True
            if body.vy > 0.0:
                body.vy = 0.0
        elif hit < 0:
            body.on_ceiling = True
            if body.vy < 0.0:
                body.vy = 0.0

        body.crushed = self.overlaps_solid(body.rect)

    def push_x(self, body: Body, dx: float) -> int:
        """Move horizontally by ``dx`` pixels without entering solids.

        Returns ``1``/``-1`` if a wall stopped the body, ``0`` otherwise.
        Solids the body already overlapped before the move (e.g. a platform
        that slid into it) are left alone: escaping them is the platform's
        job, and being stuck inside one is reported as ``crushed``.
        """
        hit = 0
        for sub in self._substeps(dx):
            pre = [body.rect.overlaps(s.rect) for s in self.solids]
            body.rect.x += sub
            for tile in self._solid_tiles(body.rect):
                if not body.rect.overlaps(tile):
                    continue  # the range includes tiles we only touch
                if sub > 0:
                    body.rect.right = tile.left
                    hit = 1
                else:
                    body.rect.left = tile.right
                    hit = -1
            for i, solid in enumerate(self.solids):
                if solid.active and not solid.one_way and not pre[i] and body.rect.overlaps(solid.rect):
                    if sub > 0:
                        body.rect.right = solid.rect.left
                        hit = 1
                    else:
                        body.rect.left = solid.rect.right
                        hit = -1
        return hit

    def push_y(self, body: Body, dy: float) -> int:
        """Move vertically by ``dy`` pixels without entering solids.

        Returns ``1`` if the body landed on something, ``-1`` if it hit a
        ceiling, ``0`` otherwise. One-way platforms only stop a body whose
        feet were above them. As in :meth:`push_x`, solids that already
        overlapped the body are left alone instead of teleporting it out.
        """
        hit = 0
        if dy == 0.0:
            return hit
        feet = body.rect.bottom
        head = body.rect.top
        for sub in self._substeps(dy):
            pre = [body.rect.overlaps(s.rect) for s in self.solids]
            body.rect.y += sub
            if sub > 0:
                if body.drop_timer <= 0.0:
                    hit = self._land_on_oneway(body, feet) or hit
                for tile in self._solid_tiles(body.rect):
                    if not body.rect.overlaps(tile):
                        continue  # the range includes tiles we only touch
                    body.rect.bottom = tile.top
                    hit = 1
                for i, solid in enumerate(self.solids):
                    if (
                        solid.active
                        and not solid.one_way
                        and not pre[i]
                        and feet <= solid.rect.top + EPS  # the feet crossed the top on this move
                        and body.rect.overlaps(solid.rect)
                    ):
                        body.rect.bottom = solid.rect.top
                        body.ground = solid
                        hit = 1
            else:
                for tile in self._solid_tiles(body.rect):
                    if not body.rect.overlaps(tile):
                        continue  # the range includes tiles we only touch
                    body.rect.top = tile.bottom
                    hit = -1
                for i, solid in enumerate(self.solids):
                    if (
                        solid.active
                        and not solid.one_way
                        and not pre[i]
                        and head >= solid.rect.bottom - EPS  # the head crossed the bottom on this move
                        and body.rect.overlaps(solid.rect)
                    ):
                        body.rect.top = solid.rect.bottom
                        hit = -1
            feet = body.rect.bottom
            head = body.rect.top
        return hit

    def overlaps_solid(self, rect: Rect) -> bool:
        """True if ``rect`` intersects a solid tile or a solid platform."""
        for tile in self._solid_tiles(rect):
            if rect.overlaps(tile):
                return True
        return any(s.active and not s.one_way and rect.overlaps(s.rect) for s in self.solids)

    # ----------------------------------------------------------------- helpers

    def _substeps(self, distance: float) -> list[float]:
        """Split a move into chunks of at most half a tile so nothing is skipped."""
        if distance == 0.0:
            return []
        count = max(1, ceil(abs(distance) / (self.tiles.tile_size * 0.5)))
        return [distance / count] * count

    def _solid_tiles(self, rect: Rect) -> Iterator[Rect]:
        size = self.tiles.tile_size
        # The bounds include tiles the rect only touches: Rect.overlaps rejects
        # exact touches, but a sub-pixel sliver past an edge must still be caught.
        for ty in range(floor(rect.top / size), floor(rect.bottom / size) + 1):
            for tx in range(floor(rect.left / size), floor(rect.right / size) + 1):
                if self.tiles.is_solid(tx, ty):
                    yield Rect(tx * size, ty * size, size, size)

    def _land_on_oneway(self, body: Body, feet: float) -> int:
        """Land on one-way tiles/platforms the body was above before this sub-step."""
        hit = 0
        rect = body.rect
        size = self.tiles.tile_size
        for ty in range(floor(rect.top / size), floor(rect.bottom / size) + 1):
            for tx in range(floor(rect.left / size), floor(rect.right / size) + 1):
                if not self.tiles.is_oneway(tx, ty):
                    continue
                if rect.overlaps(Rect(tx * size, ty * size, size, size)) and feet <= ty * size + EPS:
                    rect.bottom = ty * size
                    hit = 1
        for solid in self.solids:
            if solid.active and solid.one_way and rect.overlaps(solid.rect) and feet <= solid.rect.top + EPS:
                rect.bottom = solid.rect.top
                body.ground = solid
                hit = 1
        return hit

    def _is_riding(self, body: Body, solid: Solid) -> bool:
        """True if the body still stands on ``solid`` and should move with it.

        The tolerance reaches half a tile upwards so a platform that moved a
        whole step before the body did (elevators) does not outrun its rider.
        """
        gap = solid.rect.top - body.rect.bottom  # how far the feet are above the top
        return (
            solid.active
            and body.vy >= 0.0
            and -0.5 <= gap <= self.tiles.tile_size * 0.5
            and body.rect.x < solid.rect.x + solid.rect.w
            and body.rect.x + body.rect.w > solid.rect.x
        )

    def _carry(self, body: Body, platform: Solid) -> bool:
        """Drag the body along with the platform it stands on.

        Returns ``True`` if the body is still attached when the step ends.
        """
        rect, support = body.rect, platform.rect
        if abs(support.top - rect.bottom) <= 1.0:
            self.push_x(body, platform.dx)  # walking on it: drag along
        hit = self.push_y(body, platform.dy)
        rect, support = body.rect, platform.rect
        still_above = rect.x < support.x + support.w and rect.x + rect.w > support.x
        # A platform that sinks faster than gravity would slowly drop the body
        # through it, so keep the feet glued to its top unless something got in the way.
        if hit == 0 and still_above and rect.bottom >= support.top:
            rect.bottom = support.top
        return still_above and hit >= 0 and rect.bottom >= support.top - 1.0

    def _escape_moving_solids(self, body: Body) -> None:
        """Push the body out of a solid that moved into it, along that solid's motion."""
        rect = body.rect
        for solid in self.solids:
            if not solid.active or solid.one_way or not rect.overlaps(solid.rect):
                continue
            if solid.dx > 0.0:
                rect.left = solid.rect.right
            elif solid.dx < 0.0:
                rect.right = solid.rect.left
            if not rect.overlaps(solid.rect):
                continue
            if solid.dy > 0.0:
                rect.top = solid.rect.bottom
            elif solid.dy < 0.0:
                rect.bottom = solid.rect.top
                body.ground = solid
