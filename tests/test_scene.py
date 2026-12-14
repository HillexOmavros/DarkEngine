import pygame
import pytest

from darkengine import Game
from darkengine.scene import Scene, SceneManager


class Log:
    def __init__(self):
        self.events = []


class State(Scene, Log):
    """A scene that logs its lifecycle and input actions."""

    def __init__(self, game):
        Scene.__init__(self, game)
        Log.__init__(self)
        self.events = getattr(game, "_log", None) or []
        game._log = self.events

    def on_enter(self, **params):
        self.events.append(("enter", type(self).__name__, params))

    def on_exit(self):
        self.events.append(("exit", type(self).__name__))

    def update(self, dt):
        choice = self.menu_choice()
        if choice:
            self.events.append(choice)

    def menu_choice(self):
        return None


class Play(State):
    def menu_choice(self):
        if self.input.pressed("pause"):
            self.game.scenes.push(Pause)
            return ("push",)
        if self.input.pressed("select"):
            self.game.scenes.switch(Play)
            return ("switch",)


class Pause(State):
    transparent = True

    def menu_choice(self):
        if self.input.pressed("pause"):
            self.game.scenes.pop()
            return ("pop",)


@pytest.fixture
def game():
    g = Game("scene test", size=(64, 48), window_size=(128, 96), audio=False)
    g.input.bind("pause", pygame.K_ESCAPE, pygame.K_p)
    g._log = []
    yield g
    pygame.display.quit()
    pygame.display.set_mode((128, 96))


def test_switch_push_pop(game):
    manager = game.scenes
    assert isinstance(manager, SceneManager) and manager.current is None and len(manager) == 0

    manager.switch(Play, level=1)
    game.step_once()
    assert isinstance(manager.current, Play)
    assert game._log[0] == ("enter", "Play", {"level": 1})

    game.input.press(pygame.K_ESCAPE)
    game.step_once()
    game.step_once()  # the push lands between steps
    assert isinstance(manager.current, Pause) and len(manager) == 2
    assert ("enter", "Pause", {}) in game._log

    game.step_once()  # the press was consumed by Play, so Pause stays
    assert isinstance(manager.current, Pause)

    game.input.release(pygame.K_ESCAPE)
    game.step_once()
    game.input.press(pygame.K_ESCAPE)
    game.step_once()
    game.step_once()  # the pop lands between steps
    assert len(manager) == 1 and isinstance(manager.current, Play)
    assert ("exit", "Pause") in game._log


def test_switch_from_overlay(game):
    manager = game.scenes
    manager.switch(Play)
    game.step_once()
    game.input.press(pygame.K_RETURN)
    game.step_once()
    game.step_once()
    assert len(manager) == 1 and isinstance(manager.current, Play)
    assert ("exit", "Play") in game._log and ("enter", "Play", {}) in game._log


def test_transparent_overlay_draws_the_scene_below(game):
    manager = game.scenes
    manager.switch(Play)
    game.step_once()

    def fill(color):
        return color

    def play_draw(surface):
        surface.fill((10, 20, 30))

    def pause_draw(surface):
        surface.fill((200, 200, 200), pygame.Rect(0, 0, 8, 8))

    manager.current.draw = play_draw
    manager.push(Pause)
    game.step_once()
    manager.current.draw = pause_draw
    game.draw_once()
    assert game.canvas.get_at((20, 20))[:3] == (10, 20, 30)  # below the overlay
    assert game.canvas.get_at((2, 2))[:3] == (200, 200, 200)  # inside the overlay

    opaque = type("Opaque", (Pause,), {"transparent": False})
    manager.pop()
    game.step_once()
    manager.push(opaque)
    game.step_once()
    manager.current.draw = lambda surface: surface.fill((1, 2, 3))
    game.draw_once()
    assert game.canvas.get_at((20, 20))[:3] == (1, 2, 3)  # an opaque scene hides the one below


def test_pop_on_empty_stack_is_safe(game):
    game.scenes.pop()
    game.step_once()
    assert len(game.scenes) == 0


def test_events_go_to_the_top_scene(game):
    seen = []
    manager = game.scenes
    manager.switch(Play)
    game.step_once()
    manager.current.handle_event = lambda event: seen.append(event.type)
    manager.push(Pause)
    game.step_once()
    manager.current.handle_event = lambda event: seen.append(("pause", event.type))
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z))
    game.step_once()
    assert seen == [("pause", pygame.KEYDOWN)]  # only the top scene sees events
