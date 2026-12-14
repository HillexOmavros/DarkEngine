"""The run as a whole: menus, keys and doors, checkpoints, the boss, victory."""

import inspect
import re
import sys

import pygame
import pytest

from game import i18n, settings
from game.entities import Checkpoint, Coin, Heart, Key, Lord
from game.menus import GameOverScene, PauseScene, TitleScene, VictoryScene
from game.play import DOOR_TILES, PlayScene, clock_text
from support import DOWN, PAUSE, RIGHT, SELECT, stand

GROUND = 12 * 16  # every dungeon floor lies on row 12


def floor(rig, index=0, **options):
    """A real floor with nothing alive on it, so the tests have the place to themselves."""
    scene = rig.floor(index, **options)
    scene.floor.enemies.clear()
    return scene


def title(rig):
    return rig.show(TitleScene(rig.game, rig.session, rig.assets))


# ------------------------------------------------------------------ menus


def test_the_title_screen_starts_the_dungeon(rig):
    title(rig)
    rig.pad.tap(SELECT)
    rig.pad.step()
    scene = rig.game.scenes.current
    assert type(scene) is PlayScene
    assert scene.floor_index == 0


def test_the_language_choice_is_kept(rig):
    screen = title(rig)
    rig.pad.tap(DOWN)
    rig.pad.tap(SELECT)
    assert (rig.session.language, i18n.language()) == ("ru", "ru")
    assert screen.menu.items == ["СПУСТИТЬСЯ", "ЯЗЫК: РУССКИЙ", "ВЫХОД"]
    assert rig.storage.load()[i18n.LANGUAGE_KEY] == "ru"


def test_a_new_player_gets_the_language_of_their_system(rig, monkeypatch):
    monkeypatch.setattr(i18n.sys, "platform", "linux")
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LANG", "ru_RU.UTF-8")
    rig.storage.path.unlink()  # a first launch: there is no save file yet
    rig.load(language=None)
    assert rig.session.language == "ru"
    rig.session.set_language("en")  # the player picks English; the save file remembers it
    rig.load(language=None)
    assert rig.session.language == "en"
    rig.session.set_language("en")
    rig.load()
    assert rig.session.language == "en"  # once chosen, the save file wins


def test_the_run_keeps_its_records_in_the_save_file(rig):
    session = rig.session
    session.time, session.deaths = 12.5, 2
    session.finish(400)
    session.finish(250)
    assert (session.last_score, session.best) == (250, 400)
    session.set_muted(True)
    saved = rig.storage.load()
    assert (saved["best"], saved["muted"]) == (400, True)
    session.new_run()
    assert (session.time, session.deaths) == (0.0, 0)


@pytest.mark.parametrize("seconds, text", [(0, "0:00"), (59.9, "0:59"), (61, "1:01"), (600.5, "10:00")])
def test_the_hud_clock(seconds, text):
    assert clock_text(seconds) == text


# ------------------------------------------------------------- pausing


def test_pause_freezes_the_floor_and_resume_continues_it(rig):
    scene = floor(rig)
    rig.pad.hold(RIGHT)
    rig.pad.step(20)
    rig.pad.clear()
    frozen = (scene.player.rect.x, scene.player.body.vx, rig.session.time)
    rig.pad.tap(PAUSE)
    rig.pad.step()
    assert type(rig.game.scenes.current) is PauseScene
    assert len(rig.game.scenes) == 2
    rig.pad.step(30)
    assert (scene.player.rect.x, scene.player.body.vx, rig.session.time) == frozen
    rig.pad.tap(PAUSE)
    rig.pad.step()
    assert rig.game.scenes.current is scene
    assert len(rig.game.scenes) == 1


def test_restart_from_the_pause_menu_begins_the_floor_again(rig):
    first = floor(rig, score=120)
    first.score = 350
    rig.pad.tap(PAUSE)
    rig.pad.step()
    rig.pad.tap(DOWN)
    rig.pad.tap(SELECT)
    rig.pad.step()
    again = rig.game.scenes.current
    assert type(again) is PlayScene and again is not first
    assert (again.floor_index, again.score) == (0, 120)
    assert len(rig.game.scenes) == 1


def test_leaving_to_the_title_from_the_pause_menu(rig):
    floor(rig)
    rig.pad.tap(PAUSE)
    rig.pad.step()
    for _ in range(2):
        rig.pad.tap(DOWN)
    rig.pad.tap(SELECT)
    rig.pad.step()
    assert type(rig.game.scenes.current) is TitleScene
    assert len(rig.game.scenes) == 1


def test_retry_starts_the_floor_again_at_the_score_it_began_with(rig):
    scene = floor(rig, 1, score=300)
    scene.score = 450
    scene.player_died()
    rig.pad.step(100)
    assert type(rig.game.scenes.current) is GameOverScene
    rig.pad.tap(SELECT)
    rig.pad.step()
    again = rig.game.scenes.current
    assert type(again) is PlayScene
    assert (again.floor_index, again.score) == (1, 300)
    assert len(rig.game.scenes) == 1


# ------------------------------------------------------------ the floor


def test_a_key_is_picked_up_and_announced(rig):
    scene = floor(rig)
    player = scene.player
    key = next(item for item in scene.floor.items if isinstance(item, Key))
    stand(player, key.rect.x, key.rect.y + key.rect.h)
    rig.pad.step()
    assert (player.keys, key.remove, scene.message) == (1, True, "hint_key_found")


def test_a_heart_waits_until_the_knight_is_hurt(rig):
    scene = floor(rig)
    player = scene.player
    heart = next(item for item in scene.floor.items if isinstance(item, Heart))
    player.hearts = settings.MAX_HEARTS
    stand(player, heart.rect.x, heart.rect.y + heart.rect.h)
    rig.pad.step(30)
    assert (player.hearts, heart.remove) == (settings.MAX_HEARTS, False)
    player.hearts = settings.MAX_HEARTS - 1
    stand(player, heart.rect.x, heart.rect.y + heart.rect.h)
    rig.pad.step()
    assert (player.hearts, heart.remove) == (settings.MAX_HEARTS, True)


def test_coins_are_counted_and_scored(rig):
    scene = floor(rig)
    player = scene.player
    coin = next(item for item in scene.floor.items if isinstance(item, Coin))
    stand(player, coin.rect.x, coin.rect.y + coin.rect.h)
    rig.pad.step()
    assert (player.coins, scene.score) == (1, settings.SCORE_COIN)


def test_a_locked_door_needs_a_key(rig):
    scene = floor(rig)
    player = scene.player
    stand(player, 33 * 16 - player.rect.w - 1, GROUND)  # the vault door on floor 1
    rig.pad.step()
    assert scene.message == "hint_locked"
    assert all(scene.map.tile_at(33, ty) is not None for ty in (10, 11))
    player.keys = 1
    rig.pad.step()
    assert all(scene.map.tile_at(33, ty) is None for ty in (10, 11))
    assert player.keys == 0
    assert not any(tile.name in DOOR_TILES for _, _, tile in scene.map.tiles())


def test_a_lit_brazier_is_where_the_knight_returns(rig):
    scene = floor(rig)
    player = scene.player
    brazier = next(item for item in scene.floor.items if isinstance(item, Checkpoint))
    stand(player, brazier.rect.x + 3, brazier.rect.bottom)
    rig.pad.step()
    assert brazier.lit
    assert player.respawn_point == (brazier.x, brazier.rect.bottom)
    assert scene.message == "hint_checkpoint"
    stand(player, 200.0, GROUND)
    rig.pad.step()
    player.fall(scene.floor)
    assert player.hearts == settings.START_HEARTS - 1
    assert (player.rect.center_x, player.rect.bottom) == player.respawn_point


def test_the_exit_leads_to_the_next_floor_with_the_score_and_the_hearts(rig):
    scene = floor(rig, score=100)
    scene.player.hearts = 4
    assert not scene.floor.exit.locked
    stand(scene.player, scene.floor.exit.rect.x + 3, GROUND)
    rig.pad.step()
    assert scene.state == "clear"
    assert scene.score == 100 + settings.SCORE_HEART_LEFT * 4
    rig.pad.step(3 * 60)
    following = rig.game.scenes.current
    assert type(following) is PlayScene
    assert following.floor_index == 1
    assert (following.score, following.player.hearts) == (scene.score, 4)


def test_clearing_the_last_floor_wins_the_run_and_records_the_best_score(rig):
    scene = floor(rig, 2, score=900)
    scene.floor.exit.locked = False
    stand(scene.player, scene.floor.exit.rect.x + 3, GROUND)
    rig.pad.step(3 * 60)
    assert type(rig.game.scenes.current) is VictoryScene
    expected = 900 + settings.SCORE_HEART_LEFT * settings.START_HEARTS
    assert (rig.session.last_score, rig.session.best) == (expected, expected)
    assert rig.storage.load()["best"] == expected
    rig.pad.tap(SELECT)
    rig.pad.step()
    assert type(rig.game.scenes.current) is TitleScene


# --------------------------------------------------------------- the boss


def test_the_dungeon_lord_guards_the_way_down(rig):
    scene = rig.floor(2)  # the lair, with its lord still in it
    lord = next(enemy for enemy in scene.floor.enemies if enemy.kind == "lord")
    assert scene.floor.exit.locked
    assert sum(tile.name == "gate" for _, _, tile in scene.map.tiles()) == 6
    for _ in range(lord.hp - 1):
        lord.damage(1, scene.floor)
    assert not lord.dead and scene.floor.exit.locked
    lord.damage(1, scene.floor)
    assert lord.dead
    assert not any(tile.name == "gate" for _, _, tile in scene.map.tiles())
    assert not scene.floor.exit.locked
    assert scene.message == "hint_exit_open"
    assert scene.score == settings.SCORE_ENEMY["lord"]


def test_the_lord_hits_hard(rig):
    scene = floor(rig, 2)
    lord = Lord(scene.player.rect.right - 6, GROUND - 28)
    scene.floor.enemies.append(lord)
    rig.pad.step()
    assert scene.player.hearts == settings.START_HEARTS - lord.touch_damage


def test_the_lord_leaps_toward_the_knight(rig):
    scene = floor(rig, 2)
    lord = Lord(368.0, GROUND - 28)  # open ground, clear of the shelter walls
    scene.floor.enemies.append(lord)
    rig.pad.step()
    lord.jump_timer = 0.0
    rig.pad.step()
    assert (lord.body.vy, lord.body.vx) == (pytest.approx(-290.0 + settings.GRAVITY / 60), pytest.approx(-105.0))
    airborne = False
    for _ in range(90):
        rig.pad.step()
        airborne = airborne or not lord.body.on_ground
    assert airborne
    assert lord.body.on_ground
    assert lord.rect.x < 368.0  # and it did come closer


# ------------------------------------------------------------- technical


def drawn_colors(game):
    """The distinct colours on the virtual screen, every pixel counted."""
    game.draw_once()
    pixels = pygame.image.tobytes(game.canvas, "RGB")
    return {pixels[index:index + 3] for index in range(0, len(pixels), 3)}


@pytest.mark.parametrize("language", ["en", "ru"])
def test_every_screen_draws_in_both_languages(rig, language):
    game = rig.game
    i18n.set_language(language)
    rig.session.set_language(language)
    title(rig)
    assert len(drawn_colors(game)) > 8  # the sparse victory screen still out-draws a flat fill
    for index in range(3):
        floor(rig, index)
        assert len(drawn_colors(game)) > 16
    rig.pad.tap(PAUSE)
    rig.pad.step()
    rig.pad.clear()
    assert len(drawn_colors(game)) > 16
    rig.show(GameOverScene(game, rig.session, rig.assets))
    assert len(drawn_colors(game)) > 16
    rig.show(VictoryScene(game, rig.session, rig.assets))
    assert len(drawn_colors(game)) > 8  # the sparse victory screen still out-draws a flat fill


def test_every_sound_the_game_asks_for_exists(rig):
    used = set()
    for name in ("entities", "play", "menus"):
        source = inspect.getsource(sys.modules[f"game.{name}"])
        calls = r"(?:\b(?:sfx|play)\(|\b(?:death_sound|stomp_sound) = )([^)\n]*)"
        for call in re.findall(calls, source):
            used.update(re.findall(r'"([a-z_]+)"', call))
    assert len(used) > 10
    assert used == set(rig.game.audio.sounds)
