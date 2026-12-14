"""Title, pause, game-over and victory screens, and the run session."""

from __future__ import annotations

import math
import random

from darkengine import Menu, Scene, draw_text, scale, shade

from . import i18n
from .assets import Assets
from .play import clock_text

GOLD = (250, 204, 70)
BONE = (236, 234, 222)
DIM = (150, 156, 176)
SHADOW = (10, 8, 18)


class Session:
    """Everything that outlives a single floor: score records, language, run statistics."""

    def __init__(self, storage, floors) -> None:
        self.storage = storage
        self.floors = floors
        data = storage.load()
        self.language = data.get(i18n.LANGUAGE_KEY) or i18n.system_language()
        self.best = int(data.get("best", 0))
        self.muted = bool(data.get("muted", False))
        i18n.set_language(self.language)
        self.rng = random.Random()
        self.time = 0.0
        self.deaths = 0
        self.last_score = 0

    def floor_name(self, index: int) -> str:
        return i18n.floor_name(index)

    def new_run(self) -> None:
        self.time = 0.0
        self.deaths = 0

    def set_language(self, language: str) -> None:
        self.language = language
        i18n.set_language(language)
        self.save()

    def set_muted(self, muted: bool) -> None:
        self.muted = muted
        self.save()

    def finish(self, score: int) -> None:
        self.last_score = score
        self.best = max(self.best, score)
        self.save()

    def save(self) -> None:
        self.storage.save({i18n.LANGUAGE_KEY: self.language, "best": self.best, "muted": self.muted})


class GameScreen(Scene):
    """Shared plumbing: mute (M) and fullscreen (F11) work on every screen."""

    def on_enter(self, **params) -> None:
        if self.game.audio is not None:
            self.game.audio.set_muted(self.session.muted)

    def _system_keys(self) -> None:
        if self.game.input.pressed("mute"):
            self.session.set_muted(not self.session.muted)
            if self.game.audio is not None:
                self.game.audio.set_muted(self.session.muted)
        if self.game.input.pressed("fullscreen"):
            self.game.toggle_fullscreen()

    def _blip(self) -> None:
        self.game.audio.play("menu", 0.5)


class TitleScene(GameScreen):
    """The main menu."""

    def __init__(self, game, session: Session, assets: Assets) -> None:
        super().__init__(game)
        self.session = session
        self.assets = assets
        self.menu = Menu(["", "", ""], on_move=self._blip)

    def on_enter(self, **params) -> None:
        super().on_enter(**params)
        self.menu.index = 0
        self._refresh()
        if self.game.audio is not None:
            self.game.audio.play_music(self.assets.music, volume=0.45)

    def _refresh(self) -> None:
        self.menu.set_items([i18n.t("start"), i18n.t("language"), i18n.t("quit")], index=self.menu.index)

    def update(self, dt: float) -> None:
        self._system_keys()
        choice = self.menu.update(self.game.input, 160, 116, align="center")
        if choice == 0:
            self.game.audio.play("select")
            from .play import PlayScene

            self.session.new_run()
            self.game.scenes.switch(PlayScene(self.game, self.session, self.assets, floor_index=0))
        elif choice == 1:
            self.session.set_language("ru" if self.session.language == "en" else "en")
            self._refresh()
        elif choice == 2:
            self.game.quit()

    def draw(self, surface) -> None:
        surface.fill((15, 14, 26))
        wall = self.assets.back_wall(0)
        for y in range(0, surface.get_height(), 16):
            for x in range(0, surface.get_width(), 16):
                surface.blit(wall, (x, y))
        shade(surface, (15, 14, 26), alpha=150)
        bob = round(math.sin(self.game.time * 2.0) * 2.0)
        draw_text(surface, i18n.t("title"), (160, 30), BONE, scale=2, align="center", shadow=SHADOW)
        draw_text(surface, i18n.t("subtitle"), (160, 50), DIM, align="center")
        draw_text(surface, f"{i18n.t('best')} {self.session.best}", (316, 4), GOLD, align="right", shadow=SHADOW)
        bat = self.assets.bat[int(self.game.time * 8.0) % 2]
        surface.blit(bat, (236 - int(self.game.time * 13.0) % 190, 60 + round(math.sin(self.game.time * 3.0) * 6.0)))
        surface.blit(scale(self.assets.knight_idle, 3), (48, 66 + bob))
        surface.blit(scale(self.assets.lord[0], 2), (246, 64 - bob))
        torches = self.assets.torch
        for x in (12, 292):
            surface.blit(torches[int(self.game.time * 7.0) % 3], (x, 84))
        self.menu.draw(surface, 160, 116, align="center")
        draw_text(surface, i18n.t("controls_move"), (160, 158), DIM, align="center")
        draw_text(surface, i18n.t("controls_fight"), (160, 167), DIM, align="center")
        draw_text(surface, i18n.t("controls_extra"), (160, 176), (96, 102, 118), align="center")


class PauseScene(GameScreen):
    """An overlay menu over the paused floor."""

    transparent = True

    def __init__(self, game, session: Session, assets: Assets) -> None:
        super().__init__(game)
        self.session = session
        self.assets = assets
        self.floor = None
        self.menu = Menu(["", "", ""], on_move=self._blip)

    def on_enter(self, **params) -> None:
        super().on_enter(**params)
        self.floor = params.get("play")
        self.menu.set_items([i18n.t("resume"), i18n.t("restart"), i18n.t("to_title")])

    def update(self, dt: float) -> None:
        self._system_keys()
        if self.game.input.pressed("pause"):
            self.game.scenes.pop()
            return
        choice = self.menu.update(self.game.input, 160, 96, align="center")
        if choice == 0:
            self.game.scenes.pop()
        elif choice == 1 and self.floor is not None:
            from .play import PlayScene

            # leave the overlay, then replace the floor underneath it
            self.game.scenes.pop()
            self.game.scenes.switch(PlayScene(self.game, self.session, self.assets,
                                              floor_index=self.floor.floor_index,
                                              score=self.floor.floor_start_score))
        elif choice == 2:
            self.game.scenes.pop()
            self.game.scenes.switch(TitleScene(self.game, self.session, self.assets))

    def draw(self, surface) -> None:
        shade(surface, (10, 8, 18), alpha=170)
        draw_text(surface, i18n.t("paused"), (160, 60), BONE, scale=2, align="center", shadow=SHADOW)
        self.menu.draw(surface, 160, 96, align="center")


class GameOverScene(GameScreen):
    """Shown when the knight dies; retry restarts the floor at the score it began with."""

    transparent = True

    def __init__(self, game, session: Session, assets: Assets) -> None:
        super().__init__(game)
        self.session = session
        self.assets = assets
        self.floor_index = 0
        self.score = 0
        self.menu = Menu(["", ""], on_move=self._blip)

    def on_enter(self, **params) -> None:
        super().on_enter(**params)
        self.floor_index = params.get("floor_index", 0)
        self.score = params.get("score", 0)
        self.menu.set_items([i18n.t("retry"), i18n.t("to_title")])
        if self.game.audio is not None:
            self.game.audio.stop_music()

    def update(self, dt: float) -> None:
        self._system_keys()
        choice = self.menu.update(self.game.input, 160, 112, align="center")
        if choice == 0:
            from .play import PlayScene

            self.game.scenes.pop()
            self.game.scenes.switch(PlayScene(self.game, self.session, self.assets,
                                              floor_index=self.floor_index, score=self.score))
        elif choice == 1:
            self.game.scenes.pop()
            self.game.scenes.switch(TitleScene(self.game, self.session, self.assets))

    def draw(self, surface) -> None:
        shade(surface, (24, 8, 8), alpha=190)
        pulse = 0 if int(self.game.time * 2.0) % 2 == 0 else 1
        draw_text(surface, i18n.t("game_over"), (160, 58), (226, 64, 64) if pulse == 0 else (150, 34, 44),
                  scale=2, align="center", shadow=SHADOW)
        draw_text(surface, f"{i18n.t('score')} {self.score}", (160, 86), BONE, align="center")
        self.menu.draw(surface, 160, 112, align="center")


class VictoryScene(GameScreen):
    """The dungeon is cleared: the score screen."""

    def __init__(self, game, session: Session, assets: Assets) -> None:
        super().__init__(game)
        self.session = session
        self.assets = assets
        self.menu = Menu([""], on_move=self._blip)

    def on_enter(self, **params) -> None:
        super().on_enter(**params)
        self.menu.set_items([i18n.t("to_title")])
        if self.game.audio is not None:
            self.game.audio.stop_music()
            self.game.audio.play("floor_clear")

    def update(self, dt: float) -> None:
        self._system_keys()
        if self.menu.update(self.game.input, 160, 146, align="center") == 0:
            self.game.scenes.switch(TitleScene(self.game, self.session, self.assets))

    def draw(self, surface) -> None:
        surface.fill((15, 14, 26))
        wall = self.assets.back_wall(2)
        for y in range(0, surface.get_height(), 16):
            for x in range(0, surface.get_width(), 16):
                surface.blit(wall, (x, y))
        shade(surface, (15, 14, 26), alpha=150)
        bob = round(math.sin(self.game.time * 3.0) * 2.0)
        draw_text(surface, i18n.t("victory"), (160, 22), GOLD, scale=2, align="center", shadow=SHADOW)
        surface.blit(scale(self.assets.knight_idle, 3), (146, 48 + bob))
        spark = (255, 236, 120) if int(self.game.time * 4.0) % 2 == 0 else (92, 212, 224)
        for x, y in ((120, 60), (196, 54), (128, 84), (190, 90)):
            surface.fill(spark, (x, y + bob, 2, 2))
        session = self.session
        rows = [
            (i18n.t("score"), str(session.last_score), BONE),
            (i18n.t("best"), str(session.best), GOLD),
            (i18n.t("time"), clock_text(session.time), BONE),
            (i18n.t("deaths"), str(session.deaths), BONE),
        ]
        for index, (label, value, color) in enumerate(rows):
            y = 104 + index * 10
            draw_text(surface, label, (140, y), DIM, align="right")
            draw_text(surface, value, (164, y), color)
        self.menu.draw(surface, 160, 146, align="center")
        draw_text(surface, i18n.t("to_be_continued"), (160, 166), DIM, align="center")
