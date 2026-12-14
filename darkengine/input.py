"""Keyboard state with named actions.

The engine feeds raw key codes in (:meth:`press`, :meth:`release`); the game
asks about *actions* it has bound, so ``"jump"`` can be Space, W and Up at once::

    input.bind("jump", pygame.K_SPACE, pygame.K_w, pygame.K_UP)
    if input.pressed("jump"):   # went down during this step
        ...
    if input.held("left"):      # is down right now
        ...

This module knows nothing about pygame, which keeps it unit-testable.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable


class Input:
    """Tracks which keys are down and which changed during the current step."""

    def __init__(self) -> None:
        self._down: set[Hashable] = set()
        self._pressed: set[Hashable] = set()
        self._released: set[Hashable] = set()
        self._bindings: dict[str, tuple[Hashable, ...]] = {}
        #: Pointer position in virtual-screen coordinates.
        self.pointer: tuple[float, float] = (0.0, 0.0)
        self.pointer_down: bool = False
        self.pointer_pressed: bool = False

    # ------------------------------------------------------------- bindings

    def bind(self, action: str, *keys: Hashable) -> None:
        """Attach one or more keys to ``action`` (replaces any previous binding)."""
        if not keys:
            raise ValueError(f"action {action!r} needs at least one key")
        self._bindings[action] = tuple(keys)

    def keys_for(self, action: str) -> tuple[Hashable, ...]:
        try:
            return self._bindings[action]
        except KeyError:
            raise KeyError(f"unknown action {action!r}") from None

    # ----------------------------------------------------------- raw events

    def press(self, key: Hashable) -> None:
        if key not in self._down:
            self._down.add(key)
            self._pressed.add(key)

    def release(self, key: Hashable) -> None:
        if key in self._down:
            self._down.discard(key)
            self._released.add(key)

    def release_all(self) -> None:
        """Forget every held key (the window lost focus, so key-ups will never come)."""
        self._released.update(self._down)
        self._down.clear()

    def move_pointer(self, x: float, y: float) -> None:
        self.pointer = (x, y)

    def press_pointer(self) -> None:
        self.pointer_pressed = not self.pointer_down
        self.pointer_down = True

    def release_pointer(self) -> None:
        self.pointer_down = False

    # -------------------------------------------------------------- queries

    def held(self, action: str) -> bool:
        """True while any key of the action is down."""
        return any(key in self._down for key in self.keys_for(action))

    def pressed(self, action: str) -> bool:
        """True only during the step in which a key of the action went down."""
        return any(key in self._pressed for key in self.keys_for(action))

    def released(self, action: str) -> bool:
        return any(key in self._released for key in self.keys_for(action))

    def axis(self, negative: str, positive: str) -> int:
        """``-1``, ``0`` or ``1`` from two opposite actions (both held cancels out)."""
        return int(self.held(positive)) - int(self.held(negative))

    def any_pressed(self) -> bool:
        return bool(self._pressed)

    # ---------------------------------------------------------------- frame

    def end_step(self) -> None:
        """Clear "just changed" flags. Call once after every simulation step.

        A press stays visible until a step has actually run, so no input is
        lost on frames that run zero steps (high refresh-rate monitors).
        """
        self._pressed.clear()
        self._released.clear()
        self.pointer_pressed = False

    def bound_keys(self, actions: Iterable[str] | None = None) -> set[Hashable]:
        """All keys used by ``actions`` (or by every action)."""
        names = self._bindings if actions is None else list(actions)
        return {key for name in names for key in self._bindings[name]}
