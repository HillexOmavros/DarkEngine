import random

import pygame
import pytest

from darkengine.particles import Particles

RED = (255, 0, 0)


def test_emit_respects_capacity():
    ps = Particles(capacity=5, rng=random.Random(1))
    ps.emit(0, 0, count=12)
    assert len(ps) == 5  # oldest are reused


def test_update_kills_expired_and_applies_motion():
    ps = Particles(rng=random.Random(2))
    ps.emit(0, 0, count=3, life=(0.1, 0.1), speed=(0, 0), gravity=100.0)
    ps.update(0.05)
    assert len(ps) == 3
    assert ps._items[0].vy == pytest.approx(5.0)  # gravity pulls down (+y)
    ps.update(0.05)
    assert len(ps) == 0
    ps.update(0.05)  # updating an empty system is fine


def test_drag_slows_and_gravity_pulls():
    ps = Particles(rng=random.Random(3))
    ps.emit(0, 0, count=1, speed=(100, 100), angle=(0, 0), gravity=50.0, drag=1.0, life=(3, 3))
    particle = ps._items[0]
    assert particle.vx == pytest.approx(100.0)
    ps.update(0.5)
    assert 0.0 < particle.vx < 60.0  # drag bled half the speed off
    assert particle.vy > 0.0  # gravity pulled it down


def test_angle_90_is_up():
    ps = Particles(rng=random.Random(4))
    ps.emit(0, 0, count=1, speed=(100, 100), angle=(90, 90), gravity=0.0, life=(1, 1))
    assert ps._items[0].vy == pytest.approx(-100.0)  # screen y grows downwards
    assert ps._items[0].vx == pytest.approx(0.0, abs=1e-6)


def test_draw_paints_pixels_with_offset():
    ps = Particles(rng=random.Random(5))
    ps.emit(10, 10, count=4, speed=(0, 0), life=(2, 2), colors=(RED,), size=2)
    screen = pygame.Surface((32, 32))
    ps.draw(screen, offset=(4, 4))
    assert screen.get_at((6, 6))[:3] == RED  # particle at (10,10), size 2, minus the offset
    assert screen.get_at((7, 7))[:3] == RED
    far = pygame.Surface((32, 32))
    ps.draw(far, offset=(1000, 1000))
    assert far.get_at((6, 6))[:3] == (0, 0, 0)  # off-screen particles are skipped


def test_clear_and_bad_capacity():
    ps = Particles(capacity=3, rng=random.Random(6))
    ps.emit(0, 0, count=2)
    ps.clear()
    assert len(ps) == 0
    with pytest.raises(ValueError):
        Particles(capacity=0)
