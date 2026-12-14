"""Scenes: title screens, levels, pause menus... one of them is active at a time.

A scene is a small object with three hooks the game loop calls::

    class Title(Scene):
        def update(self, dt): ...            # simulation, ``dt`` seconds per step
        def draw(self, surface): ...         # render onto the virtual screen
        def handle_event(self, event): ...   # raw pygame events (optional)

Scenes are switched through the manager, which is available as ``game.scenes``::

    game.scenes.switch(Title)                # replace the current scene
    game.scenes.push(PauseMenu)              # put an overlay on top
    game.scenes.pop()                        # back to what was below

Extra keyword arguments are passed to the new scene's ``on_enter``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from .app import Game


class Scene:
    """Base class for game states. Override what you need; everything is optional."""

    #: Overlays set this to ``True`` so the scene below them is drawn first.
    transparent = False

    def __init__(self, game: Game) -> None:
        self.game = game

    @property
    def input(self):
        return self.game.input

    @property
    def audio(self):
        return self.game.audio

    def on_enter(self, **params) -> None:
        """Called when the scene becomes active. ``params`` come from ``switch``/``push``."""

    def on_exit(self) -> None:
        """Called when the scene is replaced or popped."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """Called for every pygame event (window, keyboard, mouse, joystick...)."""

    def update(self, dt: float) -> None:
        """Advance the simulation by one fixed step of ``dt`` seconds."""

    def draw(self, surface: pygame.Surface) -> None:
        """Draw onto ``surface``, the virtual screen of the game."""


class SceneManager:
    """A stack of scenes; the top one is active. Changes happen between steps."""

    def __init__(self, game: Game) -> None:
        self.game = game
        self._stack: list[Scene] = []
        self._pending: list[tuple[str, Scene | None, dict]] = []

    def __len__(self) -> int:
        return len(self._stack)

    @property
    def current(self) -> Scene | None:
        """The active scene, or ``None`` before the first one is switched in."""
        return self._stack[-1] if self._stack else None

    def switch(self, scene: Scene | type[Scene], **params) -> None:
        """Replace the active scene with ``scene`` (a ``Scene`` instance or subclass)."""
        self._pending.append(("switch", self._make(scene), params))

    def push(self, scene: Scene | type[Scene], **params) -> None:
        """Put ``scene`` on top of the active one (e.g. a pause menu over a level)."""
        self._pending.append(("push", self._make(scene), params))

    def pop(self) -> None:
        """Remove the active scene; the one below takes over."""
        self._pending.append(("pop", None, {}))

    def update(self, dt: float) -> None:
        self._apply()
        if self.current is not None:
            self.current.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        first = len(self._stack) - 1
        while first > 0 and self._stack[first].transparent:
            first -= 1
        for scene in self._stack[max(first, 0):]:
            scene.draw(surface)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.current is not None and not self._pending:
            self.current.handle_event(event)

    def _make(self, scene: Scene | type[Scene]) -> Scene:
        return scene if isinstance(scene, Scene) else scene(self.game)

    def _apply(self) -> None:
        for action, scene, params in self._pending:
            if action == "switch":
                if self._stack:
                    self._stack.pop().on_exit()
                self._stack.append(scene)
                scene.on_enter(**params)
            elif action == "push":
                self._stack.append(scene)
                scene.on_enter(**params)
            else:
                if self._stack:
                    self._stack.pop().on_exit()
        self._pending.clear()
