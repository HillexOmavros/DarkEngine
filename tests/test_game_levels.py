"""The three floors are well-formed: known characters, sane spawns, enough keys."""

import pytest

from darkengine.tilemap import TileMap
from game import settings
from game.assets import Assets
from game.levels import FLOORS
from game.play import DOOR_TILES, MARKERS

#: Markers whose spawn has to stand on something.
STANDING = ("player", "slime", "skeleton", "lord", "checkpoint", "exit")
MONSTERS = ("slime", "skeleton", "bat", "lord")


@pytest.fixture(scope="module")
def floors():
    """Every floor, loaded the way the game loads it."""
    return [TileMap(rows, legend=Assets(None).tiles(index), markers=MARKERS, tile_size=settings.TILE)
            for index, rows in enumerate(FLOORS)]


def test_the_dungeon_has_three_floors_of_equal_size(floors):
    assert len(floors) == 3
    assert {(floor.width, floor.height) for floor in floors} == {(66, 15)}


def test_every_floor_starts_and_ends_exactly_once(floors):
    for floor in floors:
        assert len(floor.markers_of("player")) == 1
        assert len(floor.markers_of("exit")) == 1


def test_everything_that_walks_is_given_ground(floors):
    for floor in floors:
        for marker in floor.markers:
            if marker.kind in STANDING:
                below = (marker.tx, marker.ty + 1)
                assert floor.is_solid(*below) or floor.is_oneway(*below), marker


def test_spikes_always_have_a_floor_under_them(floors):
    for floor in floors:
        for tx, ty, tile in floor.tiles():
            if tile.hazard is not None:
                assert floor.is_solid(tx, ty + 1), (tx, ty)


def test_every_locked_door_has_a_key(floors):
    for floor in floors:
        doors = {tx for tx, _, tile in floor.tiles() if tile.name in DOOR_TILES}
        assert len(floor.markers_of("key")) >= len(doors)


def test_each_floor_offers_a_checkpoint_coins_and_a_fight(floors):
    for floor in floors:
        assert floor.markers_of("checkpoint")
        assert floor.markers_of("coin")
        assert [marker.kind for marker in floor.markers if marker.kind in MONSTERS]


def test_only_the_last_floor_holds_the_dungeon_lord_and_his_gate(floors):
    for index, floor in enumerate(floors):
        last = index == len(floors) - 1
        assert bool(floor.markers_of("lord")) is last
        assert any(tile.name == "gate" for _, _, tile in floor.tiles()) is last


def test_the_portcullis_seals_the_lair(floors):
    """One gate column stands between the lord and the exit, taller than any jump."""
    floor = floors[-1]
    exit_marker = floor.markers_of("exit")[0]
    columns = {tx for tx, _, tile in floor.tiles() if tile.name == "gate"}
    assert len(columns) == 1
    column = columns.pop()
    assert column < exit_marker.tx
    ground = exit_marker.ty + 1
    for ty in range(ground - 4, ground):  # four tiles are 64px; the knight's best jump is 51px
        assert floor.is_solid(column, ty)


def test_the_exit_and_the_start_are_in_the_open(floors):
    for floor in floors:
        for kind in ("exit", "player"):
            marker = floor.markers_of(kind)[0]
            assert floor.tile_at(marker.tx, marker.ty) is None, marker
            assert floor.tile_at(marker.tx, marker.ty - 1) is None, marker
