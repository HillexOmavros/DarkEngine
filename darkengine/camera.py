"""Camera: follows a target, stays inside the world, shakes on demand.

The camera position is the world coordinate of the top-left corner of the
view. :meth:`Camera.begin` turns it into the integer pixel offset used for
drawing one frame; :meth:`Camera.apply` then converts world coordinates::

    camera.follow(player.x, player.y, dt, dead_zone=(40, 24))
    camera.update(dt)

    # in draw():
    camera.begin()
    tilemap.draw(screen, camera.offset)
    screen.blit(sprite, camera.apply(player.x, player.y))
"""

from __future__ import annotations

import math
import random

from .mathx import clamp
from .physics import Rect


class Camera:
    def __init__(
        self,
        view_size: tuple[int, int],
        world_size: tuple[int, int] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.view_w, self.view_h = view_size
        self.world_w, self.world_h = world_size if world_size else (None, None)
        #: World position of the top-left corner of the view.
        self.x = 0.0
        self.y = 0.0
        #: Where the view was at the start of the last step (see :meth:`begin`).
        self.prev_x = 0.0
        self.prev_y = 0.0
        self.rng = rng or random.Random()
        self._shake_strength = 0.0
        self._shake_time = 0.0
        self._shake_duration = 0.0
        self._ox = 0
        self._oy = 0

    # ------------------------------------------------------------- movement

    def center_on(self, x: float, y: float) -> None:
        """Put the world point ``(x, y)`` exactly in the middle of the view.

        The jump is instant: the previous position is overwritten, so nothing
        slides across the world on the frame after a respawn or a floor change.
        """
        self.x = x - self.view_w / 2
        self.y = y - self.view_h / 2
        self._clamp()
        self.prev_x, self.prev_y = self.x, self.y

    def follow(
        self,
        x: float,
        y: float,
        dt: float,
        smoothing: float = 8.0,
        dead_zone: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Glide the camera so ``(x, y)`` sits in the middle of the view.

        ``smoothing`` is how quickly it catches up (0 jumps there at once).
        ``dead_zone`` is the size of a box in the middle of the screen that the
        target may move around in without the camera reacting; it keeps the
        view steady during small jumps.
        """
        dx = x - (self.x + self.view_w / 2)
        dy = y - (self.y + self.view_h / 2)
        zone_w, zone_h = dead_zone
        excess_x = dx - zone_w / 2 if dx > zone_w / 2 else dx + zone_w / 2 if dx < -zone_w / 2 else 0.0
        excess_y = dy - zone_h / 2 if dy > zone_h / 2 else dy + zone_h / 2 if dy < -zone_h / 2 else 0.0
        k = 1.0 - math.exp(-smoothing * dt) if smoothing > 0.0 else 1.0
        self.prev_x, self.prev_y = self.x, self.y
        self.x += excess_x * k
        self.y += excess_y * k
        self._clamp()

    def _clamp(self) -> None:
        if self.world_w is not None:
            self.x = self._clamp_axis(self.x, self.world_w, self.view_w)
        if self.world_h is not None:
            self.y = self._clamp_axis(self.y, self.world_h, self.view_h)

    @staticmethod
    def _clamp_axis(position: float, world: float, view: float) -> float:
        if world <= view:
            return (world - view) / 2  # the world fits on screen: centre it
        return clamp(position, 0.0, world - view)

    # ---------------------------------------------------------------- shake

    def shake(self, strength: float, duration: float) -> None:
        """Rattle the view by up to ``strength`` pixels, fading out over ``duration`` seconds."""
        if duration <= 0.0:
            return
        if self._shake_time > 0.0:
            # keep whichever shake is currently stronger
            strength = max(strength, self._shake_strength * self._shake_time / self._shake_duration)
        self._shake_strength = strength
        self._shake_duration = duration
        self._shake_time = duration

    def update(self, dt: float) -> None:
        if self._shake_time > 0.0:
            self._shake_time = max(0.0, self._shake_time - dt)

    # -------------------------------------------------------------- drawing

    def begin(self, alpha: float = 0.0) -> None:
        """Freeze the camera for this frame: rounding to whole pixels happens here.

        Pass ``game.alpha`` to draw between the previous and the current step,
        so the view glides on 60, 120 and 144 Hz screens alike; ``begin()``
        alone shows the last completed step.
        """
        ox = self.prev_x + (self.x - self.prev_x) * alpha
        oy = self.prev_y + (self.y - self.prev_y) * alpha
        if self._shake_time > 0.0:
            strength = self._shake_strength * (self._shake_time / self._shake_duration)
            ox += self.rng.uniform(-strength, strength)
            oy += self.rng.uniform(-strength, strength)
        self._ox = round(ox)
        self._oy = round(oy)

    @property
    def offset(self) -> tuple[int, int]:
        """Integer pixel offset of the view, valid after :meth:`begin`."""
        return self._ox, self._oy

    def apply(self, x: float, y: float) -> tuple[int, int]:
        """Convert a world position to screen pixels (valid after :meth:`begin`)."""
        return round(x) - self._ox, round(y) - self._oy

    @property
    def view(self) -> Rect:
        """The part of the world currently on screen (valid after :meth:`begin`)."""
        return Rect(self._ox, self._oy, self.view_w, self.view_h)
