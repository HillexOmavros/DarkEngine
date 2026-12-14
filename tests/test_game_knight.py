"""The knight's moves, tried on a small hand-made floor."""

import pytest

from game import settings
from game.entities import Slime, Skeleton
from support import ATTACK, DOWN, JUMP, LEFT, RIGHT, stand

#: A flat gym: brick floor, one wooden ledge two tiles up, walls all around.
GYM = [
    "                ",
    "                ",
    "                ",
    "                ",
    "                ",
    "                ",
    "                ",
    "                ",
    "     ==         ",
    "                ",
    "  P             ",
    "################",
]
GYM_WITH_SPIKES = GYM[:10] + ["  P   ^         "] + GYM[11:]
GROUND = 11 * 16  # top of the gym floor
LEDGE = 8 * 16    # top of the wooden ledge
START_HEARTS = settings.START_HEARTS


def gym(rig, rows=GYM):
    """The gym with nothing else on it."""
    rig.load(rows)
    scene = rig.floor()
    scene.floor.enemies.clear()
    scene.floor.items.clear()
    return scene


def how_high(rig, hold: int) -> float:
    """How far the knight's feet rise in a jump whose button is held ``hold`` steps."""
    scene = gym(rig)
    player = scene.player
    rig.pad.hold(JUMP)
    rig.pad.step(hold)
    rig.pad.release(JUMP)
    lowest = player.rect.bottom
    for _ in range(120):
        rig.pad.step()
        lowest = min(lowest, player.rect.bottom)
    return GROUND - lowest


# ------------------------------------------------------------- running


def test_the_knight_runs_and_stops(rig):
    player = gym(rig).player
    start_x = player.rect.x
    rig.pad.hold(RIGHT)
    rig.pad.step(30)
    assert player.body.vx == pytest.approx(settings.RUN_SPEED)
    assert start_x < player.rect.x < start_x + settings.RUN_SPEED  # half a second of running
    assert (player.facing, player.body.on_ground) == (1, True)
    rig.pad.release(RIGHT)
    rig.pad.step(10)
    assert player.body.vx == 0
    stopped = player.rect.x
    rig.pad.hold(LEFT)
    rig.pad.step(60)
    assert player.rect.x < stopped
    assert player.facing == -1


# ------------------------------------------------------------- jumping


def test_a_full_hold_jumps_three_tiles_and_no_more(rig):
    assert 3 * 16 <= how_high(rig, hold=24) < 4 * 16


def test_a_quick_tap_clears_two_tiles_but_not_three(rig):
    assert 2 * 16 <= how_high(rig, hold=6) < 3 * 16


def test_a_flick_barely_leaves_the_ground(rig):
    assert how_high(rig, hold=1) < 16


def test_releasing_and_pressing_again_in_one_step_keeps_the_jump(rig):
    player = gym(rig).player
    rig.pad.hold(JUMP)
    rig.pad.step()
    rig.pad.release(JUMP)
    rig.pad.hold(JUMP)
    rig.pad.step()
    assert player.body.vy < -settings.JUMP_CUT_SPEED * 1.5  # a cut jump would sit at -115


def test_a_jump_started_before_a_ledge_still_counts_for_a_moment(rig):
    player = gym(rig).player
    stand(player, 5 * 16 + 3, LEDGE)
    rig.pad.step()
    rig.pad.hold(RIGHT)
    for _ in range(40):
        rig.pad.step()
        if not player.body.on_ground:
            break
    assert not player.body.on_ground and player.coyote > 0.0
    rig.pad.hold(JUMP)
    rig.pad.step()
    assert player.body.vy < -settings.JUMP_CUT_SPEED * 1.5


def test_a_jump_pressed_just_before_landing_fires_on_touchdown(rig):
    player = gym(rig).player
    stand(player, 5 * 16 + 3, LEDGE)
    rig.pad.hold(RIGHT)
    while player.body.on_ground or player.rect.bottom < GROUND - 12:
        rig.pad.step()
    rig.pad.hold(JUMP)
    while not player.body.on_ground:
        rig.pad.step()
    rig.pad.step()
    assert player.jumping and player.body.vy < -settings.JUMP_CUT_SPEED * 1.5


def test_down_and_jump_drops_through_a_ledge(rig):
    player = gym(rig).player
    stand(player, 5 * 16 + 3, LEDGE)
    rig.pad.step()
    assert player.body.on_ground
    rig.pad.hold(DOWN, JUMP)
    rig.pad.step(40)
    assert (player.rect.bottom, player.body.on_ground, player.jumping) == (GROUND, True, False)


# ------------------------------------------------------------- fighting


def test_the_sword_reaches_a_monster_in_front(rig):
    scene = gym(rig)
    player = scene.player
    slime = Slime(player.rect.right + 10, GROUND - 10)
    scene.floor.enemies.append(slime)
    rig.pad.tap(ATTACK)
    assert slime.dead
    assert scene.score == settings.SCORE_ENEMY["slime"]
    assert player.attack_timer > 0.0


def test_the_sword_needs_a_new_press_for_every_swing(rig):
    scene = gym(rig)
    player = scene.player
    player.invuln = 30.0  # keep the duel from shoving the knight around
    skeleton = Skeleton(player.rect.right + 10, GROUND - 15)
    scene.floor.enemies.append(skeleton)
    rig.pad.hold(ATTACK)
    rig.pad.step(45)  # holding the button down never swings twice
    assert (skeleton.hp, skeleton.dead) == (1, False)
    rig.pad.release(ATTACK)
    rig.pad.step(30)
    rig.pad.tap(ATTACK)
    assert skeleton.dead
    assert scene.score == settings.SCORE_ENEMY["skeleton"]


def test_touching_a_monster_costs_a_heart_and_pushes_the_knight_away(rig):
    scene = gym(rig)
    player = scene.player
    slime = Slime(player.rect.right - 4, GROUND - 10)
    scene.floor.enemies.append(slime)
    rig.pad.step()
    assert player.hearts == START_HEARTS - 1
    assert player.invuln > 0.0 and player.body.vx < 0.0  # shoved left, away from the slime
    rig.pad.step(20)
    assert player.hearts == START_HEARTS - 1  # invulnerable: no double hit
    assert scene.score == 0


def test_landing_on_a_monster_squashes_it_and_bounces(rig):
    scene = gym(rig)
    player = scene.player
    slime = Slime(player.rect.x, GROUND - 10)
    scene.floor.enemies.append(slime)
    stand(player, player.rect.x, GROUND - 16)
    player.body.vy = 120.0
    for _ in range(10):
        rig.pad.step()
        if slime.dead:
            break
    assert slime.dead
    assert (player.hearts, player.body.vy) == (START_HEARTS, pytest.approx(settings.STOMP_BOUNCE))
    rig.pad.step()  # nobody holds the jump button: the rebound is a rebound, not a cut jump
    assert player.body.vy == pytest.approx(settings.STOMP_BOUNCE + settings.GRAVITY / 60)


# ------------------------------------------------------------- getting hurt


def test_spikes_cost_a_heart(rig):
    player = gym(rig, GYM_WITH_SPIKES).player
    stand(player, 6 * 16 + 2, GROUND)
    rig.pad.step()
    assert player.hearts == START_HEARTS - 1


def test_falling_out_of_the_world_costs_a_heart_and_returns_to_the_last_brazier(rig):
    scene = gym(rig)
    player = scene.player
    player.respawn_point = (100.0, GROUND)
    stand(player, 60.0, GROUND)
    rig.pad.step()
    player.body.rect.y = scene.map.pixel_height + 40.0  # below the bottom of the map
    rig.pad.step()
    assert player.hearts == START_HEARTS - 1
    assert (player.rect.center_x, player.rect.bottom) == (100.0, GROUND)
    assert player.invuln > 0.0


def test_a_solid_closing_on_the_knight_costs_a_heart(rig):
    """A tile that appears inside the knight pops it on top; a heavy slab crushes."""
    from darkengine import Rect

    scene = gym(rig)
    player = scene.player
    player.respawn_point = (100.0, GROUND)
    rig.pad.step()

    class Slab:  # a Solid the knight cannot escape from (it sits still, overlapping him)
        rect = Rect(36.0, 170.0, 8.0, 8.0)
        dx = dy = 0.0
        one_way = False
        active = True

    scene.map.set_tile(2, 9, scene.map.tile_at(11, 11))  # the ceiling above the knight
    rig.pad.step()
    assert (player.rect.bottom, player.body.on_ground) == (GROUND, True)  # popped up, unharmed
    scene.floor.world.solids.append(Slab())  # the slab fills the last gap
    rig.pad.step()
    assert player.hearts == START_HEARTS - 1
    assert (player.rect.center_x, player.rect.bottom) == (100.0, GROUND)


def test_the_last_heart_ends_the_floor_with_the_game_over_screen(rig):
    from game.menus import GameOverScene
    from game.play import PlayScene

    scene = gym(rig)
    player = scene.player
    player.hearts = 1
    player.hurt(1, scene.floor, from_x=player.x + 8.0)
    assert player.dying
    rig.pad.step(60)  # a second of falling
    assert type(rig.game.scenes.current) is PlayScene
    rig.pad.step(60)  # then a short pause before the menu
    assert type(rig.game.scenes.current) is GameOverScene
    assert (scene.state, rig.session.deaths) == ("dead", 1)
