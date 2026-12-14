import pygame
import pytest

import darkengine
from darkengine import Game, Scene, draw_text, fit_window
from darkengine.ui import Menu


def test_fit_window_table():
    assert fit_window((1000, 560), (320, 180)) == (960, 540)
    assert fit_window((300, 200), (320, 180)) == (300, 200)  # too small: left alone
    assert fit_window((1000, 400), (320, 180)) == (640, 360)  # height wins
    assert fit_window((1919, 1079), (320, 180)) == (1600, 900)
    assert fit_window((320, 180), (320, 180)) == (320, 180)


class Quitter(Scene):
    def update(self, dt):
        if self.game.time >= 3 * (1 / 60):
            self.game.quit()

    def draw(self, surface):
        surface.fill((4, 8, 16))
        draw_text(surface, "BYE", (32, 20), (255, 255, 255), align="center")


class MenuScene(Scene):
    def on_enter(self):
        self.menu = Menu(["A", "B"])


@pytest.fixture
def game():
    g = Game("app test", size=(64, 48), window_size=(128, 96), audio=False)
    yield g
    pygame.display.quit()
    pygame.display.set_mode((128, 96))


def test_exports_and_version():
    assert darkengine.__version__
    assert {"Game", "Scene", "TileMap", "World", "Camera", "Particles", "draw_text"} <= set(darkengine.__all__)


def test_default_bindings(game):
    for action in ("left", "right", "up", "down", "select", "back"):
        assert game.input.keys_for(action)


def test_run_until_quit(game):
    game.run(Quitter)
    assert not game.running
    assert game.time == pytest.approx(4 * (1 / 60))  # quit() on the 4th step
    assert game.frame >= 1  # at least one frame was presented


def test_step_once_and_alpha(game):
    game.scenes.switch(MenuScene)
    game.step_once()
    assert game.time == pytest.approx(1 / 60)
    assert isinstance(game.scenes.current.menu, Menu)
    assert game.alpha == 0.0  # draw_once resets alpha; steps do not touch it yet


def test_screenshot(game):
    game.scenes.switch(Quitter)
    game.step_once()
    game.draw_once()
    shot = game.screenshot()
    assert shot.get_size() == (64, 48)
    assert shot.get_at((2, 2))[:3] == (4, 8, 16)
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "shot.png"
        game.screenshot(str(target))
        assert target.exists() and target.stat().st_size > 0


def test_window_to_virtual(game):
    # 128x96 window, 64x48 virtual screen, scale 2
    assert game.window_to_virtual((32, 24)) == (16.0, 12.0)
    assert game.window_to_virtual((0, 0)) == (0.0, 0.0)
