import random

import pytest

from darkengine.camera import Camera

WORLD = (640, 360)


@pytest.fixture
def cam():
    return Camera((320, 180), world_size=WORLD, rng=random.Random(7))


def test_center_and_clamp(cam):
    cam.center_on(-500, -500)
    assert (cam.x, cam.y) == (0.0, 0.0)
    cam.center_on(9999, 9999)
    assert (cam.x, cam.y) == (320.0, 180.0)  # 640-320, 360-180
    small = Camera((400, 200), world_size=(300, 150))
    small.center_on(100, 50)
    assert (small.x, small.y) == (-50, -25)  # world smaller than view: centred


def test_follow_with_dead_zone(cam):
    cam.center_on(160, 90)
    cam.follow(180, 90, 0.5, dead_zone=(64, 64))  # still inside the zone
    assert (cam.x, cam.y) == (0.0, 0.0)
    cam.follow(260, 90, 0.5, dead_zone=(64, 64))  # far outside: catches up smoothly
    assert cam.x > 40
    snap = Camera((320, 180), world_size=WORLD)
    snap.center_on(0, 0)
    snap.follow(200, 120, 0.016, smoothing=0.0)  # smoothing 0 jumps immediately
    assert (snap.x, snap.y) == (40.0, 30.0)


def test_shake_decays(cam):
    cam.begin()
    assert cam.offset == (0, 0)
    cam.shake(10, 0.5)
    cam.begin()
    assert cam.offset != (0, 0)  # shaken
    cam.update(0.25)
    cam.shake(4, 0.25)  # a new shake restarts, keeping the stronger value
    assert cam._shake_strength == pytest.approx(5.0)
    cam.update(1.0)
    cam.begin()
    assert cam.offset == (0, 0)  # fully decayed


def test_begin_interpolates_between_steps(cam):
    cam.center_on(160, 90)  # a snap: the previous position follows the current one
    cam.follow(260, 90, 0.5, dead_zone=(64, 64))  # glides most of the way
    assert cam.prev_x < cam.x
    cam.begin(0.0)
    assert cam.offset[0] == round(cam.prev_x)
    cam.begin(1.0)
    assert cam.offset[0] == round(cam.x)
    cam.begin(0.5)
    assert cam.offset[0] == round((cam.prev_x + cam.x) / 2)


def test_apply_and_view(cam):
    cam.center_on(240, 130)  # inside the world, no clamping
    cam.begin()
    ox, oy = cam.offset
    assert (ox, oy) == (80, 40)
    assert cam.apply(240, 130) == (160, 90)  # the centre of the view
    assert cam.apply(80, 40) == (0, 0)
    view = cam.view
    assert (view.x, view.y, view.w, view.h) == (80, 40, 320, 180)
    view.x = 999  # the view is a copy, the camera is untouched
    assert cam.offset[0] == 80
