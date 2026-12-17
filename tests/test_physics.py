import pytest

from darkengine.physics import Body, Rect, World
from darkengine.tilemap import Tile, TileMap

DT = 1 / 60
GRAVITY = 800.0

SOLID = Tile("stone", solid=True)
ONEWAY = Tile("branch", one_way=True)


def fall(world: World, body: Body, seconds: float = 2.0) -> None:
    """Simulate a falling body."""
    for _ in range(round(seconds / DT)):
        body.vy += GRAVITY * DT
        world.move(body, DT)


class Platform:
    """A moving solid for tests: call :meth:`step` before moving bodies."""

    def __init__(self, x, y, w, h, one_way=False):
        self.rect = Rect(x, y, w, h)
        self.dx = 0.0
        self.dy = 0.0
        self.one_way = one_way
        self.active = True

    def step(self, dx=0.0, dy=0.0):
        self.rect.x += dx
        self.rect.y += dy
        self.dx, self.dy = dx, dy


@pytest.fixture
def world():
    return World(TileMap(["........", "........", "########"], legend={"#": SOLID}))


# --------------------------------------------------------------------- basics

def test_rect_edges():
    rect = Rect(10, 20, 30, 40)
    assert (rect.right, rect.bottom) == (40, 60)
    rect.right = 50
    rect.bottom = 70
    assert (rect.x, rect.y) == (20, 30)
    rect.center_x = 0
    rect.center_y = 0
    assert (rect.x, rect.y) == (-15, -20)
    assert rect.contains(0, 0) and not rect.contains(-16, 0)
    assert rect.overlaps(Rect(10, 10, 10, 10))
    assert not rect.overlaps(Rect(-30, -30, 10, 10))  # touching an edge is not overlap
    assert Rect(0, 0, 2, 2).moved(1, 1) == Rect(1, 1, 2, 2)


def test_body_lands_on_floor(world):
    body = Body.at(10, 0, 12, 12)
    fall(world, body)
    assert body.on_ground and not body.on_ceiling
    assert body.rect.bottom == pytest.approx(32)
    assert body.vy == 0.0
    assert body.ground is None and body.on_wall == 0 and not body.crushed


def test_move_keeps_the_previous_position_for_smooth_drawing(world):
    body = Body.at(10, 4, 8, 8)
    world.move(body, DT)  # at rest: the previous position is the current one
    assert body.draw_rect(0.0) == body.rect
    body.vy = 60.0  # one pixel down per step, no gravity in the test
    world.move(body, DT)
    assert (body.prev.y, body.rect.y) == (pytest.approx(4.0), pytest.approx(5.0))
    assert body.draw_rect(0.0).y == pytest.approx(4.0)
    assert body.draw_rect(1.0).y == pytest.approx(5.0)
    assert body.draw_rect(0.5).y == pytest.approx(4.5)


def test_draw_rect_before_the_first_move(world):
    body = Body.at(3, 7, 8, 8)
    assert body.draw_rect(0.3) == body.rect  # nothing to interpolate with yet


def test_wall_stops_and_reports_side(world):
    body = Body.at(20, 10, 8, 8)
    for _ in range(60):
        body.vx = 100.0
        world.move(body, DT)
    assert body.on_wall == 1  # the map edge is a wall
    assert body.rect.right == pytest.approx(128)
    for _ in range(120):
        body.vx = -100.0
        world.move(body, DT)
    assert body.on_wall == -1  # pressed against the left edge now
    assert body.rect.left == pytest.approx(0)


def test_ceiling(world):
    level = World(TileMap(["########", "........", "........"], legend={"#": SOLID}))
    body = Body.at(10, 20, 8, 8)
    body.vy = -200.0
    level.move(body, DT)
    level.move(body, DT)  # the first step only approaches the ceiling
    assert body.on_ceiling and body.vy == 0.0
    assert body.rect.top == pytest.approx(16)


def test_substeps_prevent_tunneling():
    level = World(TileMap(
        [
            "............",
            "............",
            "............",
            ".....#......",
            ".....#......",
            "............",
            "............",
            "############",
        ],
        legend={"#": SOLID},
    ))
    body = Body.at(2, 0, 8, 8)
    for _ in range(6):
        body.vy = 2000.0  # would cross a whole 16px tile in one step
        level.move(body, DT)
    assert body.on_ground
    assert body.rect.bottom == pytest.approx(112)


# ------------------------------------------------------------------- one-way

def test_oneway_tile_catches_only_from_above():
    level = World(TileMap(["........", "........", "----....", "########"], legend={"#": SOLID, "-": ONEWAY}))
    body = Body.at(8, 0, 8, 8)
    fall(level, body, 1.0)
    assert body.on_ground and body.rect.bottom == pytest.approx(32)

    # rising from below passes through
    jumper = Body.at(8, 40, 8, 8)
    jumper.vy = -300.0
    level.move(jumper, DT)
    assert not jumper.on_ceiling
    assert jumper.rect.bottom == pytest.approx(43)  # moved up freely through the branch


def test_drop_through_oneway():
    level = World(TileMap(["........", "........", "----....", "########"], legend={"#": SOLID, "-": ONEWAY}))
    body = Body.at(8, 0, 8, 8)
    fall(level, body, 1.0)
    assert body.rect.bottom == pytest.approx(32)
    body.drop_timer = 0.3
    body.vy = 40.0
    for _ in range(30):
        body.vy += GRAVITY * DT
        level.move(body, DT)
    assert body.rect.bottom == pytest.approx(48)  # fell through the branch onto the stone


# ------------------------------------------------------------- moving solids

def test_platform_carries_body():
    level = World(TileMap(["..........", "..........", "##########"], legend={"#": SOLID}))
    plat = Platform(0, 24, 24, 8)
    level.solids.append(plat)
    body = Body.at(8, 16, 8, 8)
    body.vy = 100.0
    level.move(body, DT)
    assert body.ground is plat and body.rect.bottom == pytest.approx(24)

    plat.step(dx=6, dy=0)
    level.move(body, DT)
    assert body.rect.x == pytest.approx(14)  # carried along
    assert body.ground is plat

    plat.step(dx=6, dy=0)
    body.rect.x = 38  # step off the platform
    level.move(body, DT)
    assert body.ground is None and not body.on_ground


def test_elevator_lifts_body_from_below():
    level = World(TileMap(["............", "............", "............", "............", "############"], legend={"#": SOLID}))
    plat = Platform(4, 56, 16, 8)
    level.solids.append(plat)
    body = Body.at(8, 36, 8, 8)
    for _ in range(40):
        plat.step(dy=-1.5)
        body.vy += GRAVITY * DT
        level.move(body, DT)
    assert body.ground is plat
    assert body.rect.bottom == pytest.approx(plat.rect.top)
    assert body.rect.top < 20  # was lifted well above the start


def test_descending_platform_does_not_lose_the_rider():
    level = World(TileMap([".............."] * 9 + ["##############"], legend={"#": SOLID}))
    plat = Platform(4, 48, 24, 8)
    level.solids.append(plat)
    body = Body.at(10, 40, 8, 8)
    body.vy = 100.0
    level.move(body, DT)
    assert body.ground is plat
    for _ in range(30):
        plat.step(dy=2.5)  # sinks faster than gravity would pull
        body.vy += GRAVITY * DT
        level.move(body, DT)
        assert body.ground is plat  # never loses the rider, not even for one step
        assert body.rect.bottom == pytest.approx(plat.rect.top)


def test_platform_pushes_body_sideways():
    level = World(TileMap(["..............", "..............", "##############"], legend={"#": SOLID}))
    plat = Platform(10, 16, 8, 8)
    level.solids.append(plat)
    body = Body.at(20, 16, 8, 8)
    plat.step(dx=4)
    level.move(body, DT)
    assert body.rect.left == pytest.approx(22)  # pushed right, in front of the platform
    assert not body.crushed


def test_squeezed_body_is_crushed():
    level = World(TileMap(["..........", "..........", "..........", "##########"], legend={"#": SOLID}))
    plat = Platform(2, 24, 16, 8)  # descends onto a body standing on the floor
    level.solids.append(plat)
    body = Body.at(6, 32, 8, 8)  # spawns right below the platform, never inside it
    fall(level, body, 0.5)
    assert body.rect.bottom == pytest.approx(48)
    assert not body.crushed
    for _ in range(20):
        plat.step(dy=1.0)
        body.vy += GRAVITY * DT
        level.move(body, DT)
    assert body.crushed  # squeezed between the platform and the floor
    assert body.rect.bottom == pytest.approx(48)  # never pushed into the floor tiles


def test_inactive_and_oneway_solids_are_ignored():
    level = World(TileMap(["........", "........", "########"], legend={"#": SOLID}))
    ghost = Platform(4, 8, 8, 8)
    ghost.active = False
    branch = Platform(16, 8, 8, 8, one_way=True)
    level.solids += [ghost, branch]
    body = Body.at(4, 0, 8, 8)
    body.vx = 100.0
    level.move(body, DT)
    assert not body.on_wall  # flew through the inactive solid
    body2 = Body.at(16, 0, 8, 8)
    fall(level, body2, 0.5)
    assert body2.rect.bottom == pytest.approx(8)  # landed on the one-way platform
    assert body2.ground is branch
