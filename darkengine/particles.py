"""A tiny pooled particle system.

Particles are coloured squares: cheap to update, cheap to draw, and all a
pixel-art game needs for dust, sparks, blood and explosions::

    particles = Particles()
    particles.emit(x, y, count=12, colors=(RED, ORANGE), speed=(40, 120),
                   angle=(60, 120), gravity=300, life=(0.3, 0.6))
    particles.update(dt)
    particles.draw(screen, camera.offset)

Angles are in degrees, counter-clockwise from "to the right"; 90 is up.
"""

from __future__ import annotations

import math
import random

Color = tuple[int, int, int]


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity", "drag")

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float,
        color: Color,
        size: int,
        gravity: float,
        drag: float,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.gravity = gravity
        self.drag = drag


class Particles:
    """A fixed-size pool; when it is full the oldest particles are reused."""

    def __init__(self, capacity: int = 512, rng: random.Random | None = None) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.rng = rng or random.Random()
        self._items: list[Particle] = []

    def __len__(self) -> int:
        return len(self._items)

    def emit(
        self,
        x: float,
        y: float,
        count: int = 1,
        *,
        speed: tuple[float, float] = (20.0, 80.0),
        angle: tuple[float, float] = (0.0, 360.0),
        life: tuple[float, float] = (0.3, 0.8),
        gravity: float = 0.0,
        drag: float = 0.0,
        colors: tuple[Color, ...] = ((255, 255, 255),),
        size: int = 1,
        spread: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Spawn ``count`` particles around ``(x, y)``.

        ``speed``, ``angle`` and ``life`` are ``(min, max)`` ranges, every
        particle picks a random value inside them. ``spread`` adds random
        position jitter so particles do not all start on the same pixel.
        """
        rng = self.rng
        uniform = rng.uniform
        for _ in range(count):
            direction = math.radians(uniform(angle[0], angle[1]))
            velocity = uniform(speed[0], speed[1])
            particle = Particle(
                x + uniform(-spread[0], spread[0]),
                y + uniform(-spread[1], spread[1]),
                math.cos(direction) * velocity,
                -math.sin(direction) * velocity,  # screen y points down
                uniform(life[0], life[1]),
                colors[rng.randrange(len(colors))],
                size,
                gravity,
                drag,
            )
            if len(self._items) >= self.capacity:
                self._items.pop(0)
            self._items.append(particle)

    def update(self, dt: float) -> None:
        items = self._items
        alive = 0
        for particle in items:
            particle.life -= dt
            if particle.life <= 0.0:
                continue
            slow = max(0.0, 1.0 - particle.drag * dt)
            particle.vx *= slow
            particle.vy = particle.vy * slow + particle.gravity * dt
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
            items[alive] = particle
            alive += 1
        del items[alive:]

    def draw(self, surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Draw every particle as a filled square, scrolled by ``offset``."""
        ox, oy = offset
        width, height = surface.get_size()
        fill = surface.fill
        for particle in self._items:
            x = round(particle.x) - ox
            y = round(particle.y) - oy
            if x + particle.size <= 0 or y + particle.size <= 0 or x >= width or y >= height:
                continue
            fill(particle.color, (x, y, particle.size, particle.size))

    def clear(self) -> None:
        self._items.clear()
