"""Helpers for driving the game in tests: a key pad and a ready-to-play rig."""

from darkengine.storage import Storage
from game.main import create_game
from game.menus import Session

#: Key codes exactly as the real game binds them (see ``game.main.create_game``).
RIGHT, LEFT, DOWN, JUMP, ATTACK = 100, 97, 115, 32, 120  # D, A, S, Space, X
PAUSE, SELECT = 27, 13                                    # Escape, Enter


class Pad:
    """Feeds key presses to the engine, one simulation step at a time.

    Keys stay down until they are released, exactly like on a keyboard.
    """

    def __init__(self, game) -> None:
        self.game = game

    def hold(self, *keys: int) -> None:
        for key in keys:
            self.game.input.press(key)

    def release(self, *keys: int) -> None:
        for key in keys:
            self.game.input.release(key)

    def tap(self, *keys: int) -> None:
        self.hold(*keys)
        self.step()
        self.release(*keys)

    def step(self, frames: int = 1) -> None:
        for _ in range(frames):
            self.game.step_once()

    def clear(self) -> None:
        self.release(*self.game.input.bound_keys())


class Rig:
    """A game with a private save file, plus helpers to drive it."""

    def __init__(self, folder) -> None:
        self.storage = Storage("DungeonKnightTests", folder=folder)
        self.game, self.session, self.assets = create_game(self.storage)
        self.session.set_language("en")  # whatever the machine speaks, the tests read English
        self.pad = Pad(self.game)

    def load(self, *floors, language: str | None = "en") -> None:
        """Replace the dungeon: hand-made floors for the mechanics tests.

        ``language`` pins the UI language; ``None`` keeps whatever the save
        file (or the system, on a first launch) says.
        """
        self.session = Session(self.storage, list(floors))
        if language is not None:
            self.session.set_language(language)

    def floor(self, index: int = 0, **options):
        """Enter floor ``index`` and let the scene settle for one step."""
        from game.play import PlayScene

        return self.show(PlayScene(self.game, self.session, self.assets, floor_index=index, **options))

    def show(self, scene):
        """Make ``scene`` the active one."""
        self.game.scenes.switch(scene)
        self.game.step_once()
        return scene


def stand(actor, x: float, bottom: float) -> None:
    """Put an actor at ``x`` with its feet on ``bottom``, at rest."""
    actor.body.rect.x = x
    actor.body.rect.bottom = bottom
    actor.body.vx = actor.body.vy = 0.0
