"""The play scene: one dungeon floor, its HUD and its flow."""

from __future__ import annotations

import pygame

from darkengine import Camera, Particles, Rect, Scene, TileMap, World, approach, draw_text, shade

from . import i18n, settings
from .assets import THEMES, Assets
from .entities import (
    Bat,
    Checkpoint,
    Coin,
    ExitDoor,
    Heart,
    Key,
    Lord,
    MovingPlatform,
    Player,
    Room,
    Skeleton,
    Slime,
)

#: Map characters that are spawn points (or platform rails) rather than tiles.
MARKERS = {
    "P": "player", "s": "slime", "x": "skeleton", "a": "bat", "L": "lord",
    "o": "coin", "h": "heart", "k": "key", "C": "checkpoint", "E": "exit",
    "M": "platform", "N": "lift", "-": "rail", "|": "rail",
}
DOOR_TILES = ("door_bottom", "door_top")

GOLD = (250, 204, 70)
BONE = (236, 234, 222)
DIM = (150, 156, 176)
SHADOW = (10, 8, 18)


def clock_text(seconds: float) -> str:
    """``M:SS`` for the HUD timer."""
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"


class Floor(Room):
    """The floor as entities see it. Every hook is forwarded to the scene."""

    def __init__(self, game, assets: Assets, scene: PlayScene) -> None:
        super().__init__(game, assets)
        self.scene = scene
        self.items: list = []
        self.platforms: list[MovingPlatform] = []
        self.exit: ExitDoor | None = None
        self.gate_tile = None

    def shake(self, strength: float, duration: float) -> None:
        self.scene.camera.shake(strength, duration)

    def flash(self, key: str) -> None:
        self.scene.show_message(key)

    def snap_camera(self) -> None:
        self.scene.camera.center_on(self.player.x, self.player.rect.center_y)

    def enemy_killed(self, enemy) -> None:
        self.scene.score += settings.SCORE_ENEMY.get(enemy.kind, 0)

    def coin_collected(self) -> None:
        self.scene.score += settings.SCORE_COIN

    def floor_cleared(self) -> None:
        self.scene.floor_cleared()

    def player_died(self) -> None:
        self.scene.player_died()

    def on_lord_defeated(self) -> None:
        """Crumble the portcullis and light the way down."""
        size = self.map.tile_size
        for tx, ty, tile in list(self.map.tiles()):
            if tile is self.gate_tile:
                self.map.set_tile(tx, ty, None)
                self.burst(tx * size + 8, ty * size + 8, 8, [(126, 134, 158), (18, 16, 28)],
                           speed=(40, 120), gravity=300, life=(0.4, 0.9))
        if self.exit is not None:
            self.exit.locked = False
        self.sfx("crumble")
        self.scene.camera.shake(4.0, 0.5)
        self.flash("hint_exit_open")


class PlayScene(Scene):
    """Runs one floor: updates everything, draws the dungeon and the HUD."""

    def __init__(self, game, session, assets: Assets, floor_index: int,
                 score: int = 0, hearts: int | None = None) -> None:
        super().__init__(game)
        self.session = session
        self.assets = assets
        self.floor_index = floor_index
        self.score = score
        #: Score to restore if the knight dies and the floor is retried.
        self.floor_start_score = score
        self.state = "play"          # play / clear / dead
        self.state_time = 0.0
        self.message: str | None = None
        self.message_time = 0.0
        self.hint = None
        self.hint_delay = settings.BANNER_TIME + 0.2
        self._look = 0.0  # smoothed look-ahead: eases sideways instead of jumping

        self.floor = self._build(floor_index)
        self.map = self.floor.map
        self.player = self.floor.player
        if hearts is not None:
            self.player.hearts = hearts
        self.camera = Camera(settings.VIRTUAL_SIZE, rng=session.rng,
                             world_size=(self.map.pixel_width, self.map.pixel_height))
        self.camera.center_on(self.player.x, self.player.rect.center_y)
        self.banner_time = settings.BANNER_TIME

    def on_enter(self, **params) -> None:
        audio = self.game.audio
        if audio is None:
            return
        audio.set_muted(self.session.muted)
        boss = any(enemy.kind == "lord" for enemy in self.floor.enemies)
        audio.play_music(self.assets.boss_music if boss else self.assets.music, volume=0.45)

    # ---------------------------------------------------------------- build

    def _build(self, floor_index: int) -> Floor:
        tiles = self.assets.tiles(floor_index)
        level_map = TileMap(self.session.floors[floor_index], legend=tiles, markers=MARKERS,
                            tile_size=settings.TILE)
        # exposed brick gets a lit top edge
        top = self.assets.brick_top(floor_index)
        for tx, ty, tile in list(level_map.tiles()):
            if tile.name == "brick" and not level_map.is_solid(tx, ty - 1):
                level_map.set_tile(tx, ty, top)

        floor = Floor(self.game, self.assets, self)
        floor.map = level_map
        floor.world = World(level_map)
        floor.particles = Particles(capacity=600, rng=self.session.rng)
        floor.gate_tile = tiles["G"]
        rails = {(marker.tx, marker.ty) for marker in level_map.markers if marker.kind == "rail"}

        size = settings.TILE
        for marker in level_map.markers:
            x, y = marker.tx * size, marker.ty * size
            kind = marker.kind
            if kind == "rail":
                continue
            if kind == "player":
                floor.player = Player(x + 3, y + 1)
            elif kind == "slime":
                floor.enemies.append(Slime(x + 2, y + 6))
            elif kind == "skeleton":
                floor.enemies.append(Skeleton(x + 3, y + 1))
            elif kind == "bat":
                floor.enemies.append(Bat(x + 3, y + 5))
            elif kind == "lord":
                floor.enemies.append(Lord(x + 7, y + 4))
            elif kind == "coin":
                floor.items.append(Coin(x + 3, y + 3))
            elif kind in ("heart", "key"):
                floor.items.append((Heart if kind == "heart" else Key)(x + 3, y + 3))
            elif kind == "checkpoint":
                floor.items.append(Checkpoint(x, y - 16))
            elif kind == "exit":
                floor.exit = ExitDoor(x, y - 16)
                floor.items.append(floor.exit)
            elif kind == "platform":
                length = 1
                while (marker.tx + length, marker.ty) in rails:
                    length += 1
                floor.platforms.append(MovingPlatform(x, y + 5, length, 0))
            elif kind == "lift":
                length = 1
                while (marker.tx, marker.ty + length) in rails:
                    length += 1
                floor.platforms.append(MovingPlatform(x - 4, y + 5, 0, length))
        floor.world.solids.extend(floor.platforms)
        if floor.player is None:  # a hand-edited map without a start
            floor.player = Player(3 * size, 11 * size)
        if floor.exit is None:
            floor.exit = ExitDoor(-100, -100, locked=True)

        boss = any(enemy.kind == "lord" for enemy in floor.enemies)
        floor.exit.locked = boss
        self.hint = ("hint_boss" if boss else "hint_key" if any(isinstance(item, Key) for item in floor.items)
                     else "hint_sword")
        return floor

    # ------------------------------------------------------------------ flow

    def show_message(self, key: str) -> None:
        self.message = key
        self.message_time = 1.8

    def floor_cleared(self) -> None:
        if self.state != "play":
            return
        self.state = "clear"
        self.state_time = 0.0
        self.score += settings.SCORE_HEART_LEFT * self.player.hearts
        self.floor.sfx("floor_clear")

    def player_died(self) -> None:
        if self.state != "play":
            return
        self.state = "dead"
        self.state_time = 0.0
        self.session.deaths += 1

    def _advance(self) -> None:
        from .menus import VictoryScene

        if self.floor_index + 1 < len(self.session.floors):
            self.game.scenes.switch(PlayScene(self.game, self.session, self.assets,
                                              floor_index=self.floor_index + 1, score=self.score,
                                              hearts=self.player.hearts))
        else:
            self.session.finish(self.score)
            self.game.scenes.switch(VictoryScene(self.game, self.session, self.assets))

    # ---------------------------------------------------------------- update

    def update(self, dt: float) -> None:
        floor = self.floor
        if self.state == "play":
            if self.game.input.pressed("pause"):
                from .menus import PauseScene

                self.game.scenes.push(PauseScene(self.game, self.session, self.assets), play=self)
                return
            self._system_keys()
            self.banner_time = max(0.0, self.banner_time - dt)
            if self.hint is not None:
                self.hint_delay -= dt
                if self.hint_delay <= 0.0:
                    self.show_message(self.hint)
                    self.hint = None
            self.session.time += dt
            for platform in floor.platforms:
                platform.update(dt, floor)
            self.player.update(dt, floor)
            for enemy in floor.enemies:
                if not enemy.dead:
                    enemy.update(dt, floor)
            for item in floor.items:
                item.update(dt, floor)
            self._touches()
            floor.items = [item for item in floor.items if not item.remove]
        else:
            self.state_time += dt
            self.player.update(dt, floor)
            if self.state == "clear" and self.state_time > 2.2:
                self._advance()
            elif self.state == "dead" and self.state_time > 0.5:
                from .menus import GameOverScene

                self.game.scenes.push(GameOverScene(self.game, self.session, self.assets),
                                      floor_index=self.floor_index, score=self.floor_start_score)
        self.message_time = max(0.0, self.message_time - dt)
        floor.particles.update(dt)
        player = self.player
        look_target = 12.0 * player.facing if abs(player.body.vx) > 30.0 else 0.0
        self._look = approach(self._look, look_target, 90.0 * dt)
        self.camera.follow(player.x + self._look, player.rect.center_y, dt,
                           smoothing=settings.CAMERA_SMOOTHING, dead_zone=settings.CAMERA_DEAD_ZONE)
        self.camera.update(dt)

    def _system_keys(self) -> None:
        """Mute and fullscreen work on every screen."""
        if self.game.input.pressed("mute"):
            self.session.set_muted(not self.session.muted)
            if self.game.audio is not None:
                self.game.audio.set_muted(self.session.muted)
        if self.game.input.pressed("fullscreen"):
            self.game.toggle_fullscreen()

    def _touches(self) -> None:
        player, floor = self.player, self.floor
        if player.dying:
            return
        for enemy in floor.enemies:
            if enemy.dead or not enemy.rect.overlaps(player.rect):
                continue
            stomp = player.body.vy > 40.0 and player.rect.bottom - enemy.rect.top < 9.0
            if stomp:
                enemy.damage(1, floor)
                player.bounce()
                floor.sfx(enemy.stomp_sound)
            else:
                player.hurt(enemy.touch_damage, floor, from_x=enemy.x)
        if player.invuln <= 0.0 and not player.dying:
            for _ in floor.map.hazards_in(player.rect):
                player.hurt(1, floor, from_x=player.x + player.facing * 8)
                break
        self._doors()

    def _doors(self) -> None:
        """Touching a locked door with a key opens it; without one, show a hint."""
        player, floor, size = self.player, self.floor, settings.TILE
        reach = Rect(player.rect.x - 2, player.rect.y, player.rect.w + 4, player.rect.h)
        columns = set()
        for ty in range(max(0, int(reach.top // size)), min(floor.map.height, int(reach.bottom // size) + 1)):
            for tx in range(max(0, int(reach.left // size)), min(floor.map.width, int(reach.right // size) + 1)):
                tile = floor.map.tile_at(tx, ty)
                if tile is not None and tile.name in DOOR_TILES and reach.overlaps(Rect(tx * size, ty * size, size, size)):
                    columns.add(tx)
        if not columns:
            return
        if player.keys <= 0:
            if self.message != "hint_locked":
                self.show_message("hint_locked")
            return
        player.keys -= 1
        for tx, ty, tile in list(floor.map.tiles()):  # the whole door goes, not just the half touched
            if tile is not None and tile.name in DOOR_TILES and tx in columns:
                floor.map.set_tile(tx, ty, None)
                floor.burst(tx * size + 8, ty * size + 8, 12, [(176, 128, 36), (84, 54, 36)],
                            speed=(40, 110), gravity=300)
        floor.sfx("door")
        self.camera.shake(2.0, 0.2)

    # ------------------------------------------------------------------ draw

    def draw(self, surface: pygame.Surface) -> None:
        floor = self.floor
        surface.fill(THEMES[self.floor_index]["bg"])
        self.camera.begin(self.game.alpha)
        view = self.camera
        self._back_wall(surface)
        floor.map.draw(surface, view.offset, time=self.game.time)
        for item in floor.items:
            item.draw(surface, view, floor)
        for platform in floor.platforms:
            platform.draw(surface, view, floor)
        for enemy in floor.enemies:
            enemy.draw(surface, view, floor)
        self.player.draw(surface, view, floor)
        floor.particles.draw(surface, view.offset)
        self._hud(surface)
        if self.banner_time > 0.0:
            name = self.session.floor_name(self.floor_index)
            self._banner(surface, f"{i18n.t('floor')} {self.floor_index + 1}: {name}", 62)
        if self.state == "clear":
            self._banner(surface, i18n.t("floor_cleared"), 66, scale=2, color=GOLD)
        if self.message_time > 0.0 and self.message:
            self._banner(surface, i18n.t(self.message), 124, color=GOLD)

    def _back_wall(self, surface: pygame.Surface) -> None:
        """Sparse wall panels behind everything, scrolling slower than the floor for depth."""
        tile = self.assets.back_wall(self.floor_index)
        ox, oy = self.camera.offset
        width, height = surface.get_size()
        px, py = ox * 0.5, oy * 0.5
        for y in range(int(py) // 32 * 32 - 32, int(py) + height + 32, 32):
            for x in range(int(px) // 32 * 32 - 32, int(px) + width + 32, 32):
                surface.blit(tile, (round(x - px), round(y - py)))
        shade(surface, THEMES[self.floor_index]["bg"], alpha=72)

    def _hud(self, surface: pygame.Surface) -> None:
        player = self.player
        for index in range(settings.MAX_HEARTS):
            image = self.assets.heart if index < player.hearts else self.assets.heart_empty
            surface.blit(image, (3 + index * 9, 2))
        surface.blit(self.assets.coin[0], (54, 1))
        draw_text(surface, str(player.coins), (66, 4), GOLD, shadow=SHADOW)
        if player.keys:
            surface.blit(self.assets.key, (82, 1))
            draw_text(surface, str(player.keys), (98, 4), GOLD, shadow=SHADOW)
        draw_text(surface, clock_text(self.session.time), (160, 4), (200, 206, 222), align="center", shadow=SHADOW)
        draw_text(surface, f"{i18n.t('score')} {self.score}", (316, 4), BONE, align="right", shadow=SHADOW)
        draw_text(surface, f"{i18n.t('floor')} {self.floor_index + 1}", (316, 13), DIM, align="right", shadow=SHADOW)
        if self.session.muted:
            draw_text(surface, i18n.t("muted"), (4, 170), DIM, shadow=SHADOW)

    @staticmethod
    def _banner(surface: pygame.Surface, text: str, y: int, scale: int = 1, color=BONE) -> None:
        draw_text(surface, text, (160, y), color, scale=scale, align="center", shadow=SHADOW)
