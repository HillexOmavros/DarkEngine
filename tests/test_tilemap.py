import pygame
import pytest

from darkengine.physics import Rect
from darkengine.tilemap import Tile, TileMap

STONE_IMG = pygame.Surface((16, 16))
STONE_IMG.fill((200, 100, 50))
BRANCH_IMG = pygame.Surface((16, 16))
BRANCH_IMG.fill((120, 80, 40))
COIN_FRAMES = tuple(pygame.Surface((16, 16)) for _ in range(4))

STONE = Tile("stone", solid=True, frames=(STONE_IMG,))
BRANCH = Tile("branch", one_way=True, frames=(BRANCH_IMG,))
SPIKE = Tile("spike", hazard=(2, 10, 12, 6))
COIN = Tile("coin", frames=COIN_FRAMES, fps=8)

LEVEL = [
    "............",
    "..o.....c...",
    "..####..----",
    "##..#.......",
    "^^^^^^^^^^^^",
]
LEGEND = {"#": STONE, "-": BRANCH, "^": SPIKE, "c": COIN}
MARKERS = {"o": "player"}


@pytest.fixture
def level():
    return TileMap(LEVEL, legend=LEGEND, markers=MARKERS, tile_size=16)


def test_dimensions_and_bounds(level):
    assert (level.width, level.height) == (12, 5)
    assert (level.pixel_width, level.pixel_height) == (192, 80)
    assert level.tile_at(2, 2) is STONE
    assert level.tile_at(100, 0) is None
    assert level.tile_at(0, -1) is None


def test_solidity_rules(level):
    assert level.is_solid(2, 2) and not level.is_solid(0, 0)
    assert not level.is_solid(8, 2)  # one-way is not solid
    assert level.is_solid(-1, 2) and level.is_solid(12, 2)  # sides are walls
    assert not level.is_solid(0, -3) and not level.is_solid(0, 99)  # top/bottom open
    assert level.is_oneway(8, 2) and not level.is_oneway(2, 2)


def test_markers_and_errors():
    level = TileMap([".o.o.", "....."], markers={"o": "goblin"})
    assert [(m.kind, m.tx, m.ty) for m in level.markers] == [("goblin", 1, 0), ("goblin", 3, 0)]
    assert level.markers_of("goblin")[1].tx == 3 and level.markers_of("none") == []
    with pytest.raises(ValueError, match="same length"):
        TileMap(["ab", "abc"])
    with pytest.raises(ValueError, match="unknown character"):
        TileMap(["a?b"], legend={"a": STONE})
    with pytest.raises(ValueError, match="both a tile and a marker"):
        TileMap(["x"], legend={"x": STONE}, markers={"x": "player"})
    with pytest.raises(ValueError, match="at least one row"):
        TileMap([])


def test_tiles_iteration_and_animated_image(level):
    names = {tile.name for _, _, tile in level.tiles()}
    assert names == {"stone", "branch", "spike", "coin"}
    assert COIN.image(0.0) is COIN_FRAMES[0]
    assert COIN.image(0.2) is COIN_FRAMES[1]  # 8 fps -> a new frame every 0.125 s
    assert COIN.image(5.0) is COIN_FRAMES[0]  # wraps
    assert STONE.image(3.0) is STONE_IMG  # single frame: always the same one
    assert SPIKE.image(1.0) is None  # frameless tiles are invisible


def test_hazard_boxes(level):
    spikes = list(level.hazards_in(Rect(0, 64, 192, 16)))
    assert len(spikes) == 12  # the whole bottom row
    assert all(box.h == 6 for box in spikes)  # smaller than the tile: fair hitboxes
    assert all(box.y == 64 + 10 for box in spikes)
    assert list(level.hazards_in(Rect(0, 0, 192, 16))) == []


def test_set_tile(level):
    level.set_tile(0, 0, STONE)
    assert level.tile_at(0, 0) is STONE
    level.set_tile(0, 0, None)
    assert level.tile_at(0, 0) is None
    with pytest.raises(IndexError):
        level.set_tile(50, 0, STONE)
    with pytest.raises(ValueError):
        TileMap(["123456789012"], legend=LEGEND, markers=MARKERS)  # digits are not in the legend


def test_draw_scrolls_and_culls(level):
    screen = pygame.Surface((64, 32))
    level.draw(screen, offset=(32, 32), time=0.0)
    assert screen.get_at((0, 0))[:3] == (200, 100, 50)  # stone tile (2,2) at world (32,32)
    level.draw(screen, offset=(16, 16), time=0.0)
    assert screen.get_at((16, 16))[:3] == (200, 100, 50)  # scrolled by one tile
    culled = pygame.Surface((64, 32))
    level.draw(culled, offset=(9999, -9999), time=0.0)
    assert culled.get_at((0, 0))[:3] == (0, 0, 0)  # everything outside the view is skipped
