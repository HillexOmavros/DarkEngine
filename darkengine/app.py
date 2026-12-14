"""The game object: window, fixed-timestep loop, input, audio and scenes.

``Game`` owns everything an engine user touches every frame::

    game = Game("My Game", size=(320, 180))
    game.run(TitleScreen)

The simulation always advances in fixed steps (``step`` seconds, 1/60 by
default) however fast or slow the display is, which keeps jumps and timers
identical on every machine. ``game.alpha`` (0..1) says how far into the next
step the current frame is, for drawing in-between positions.
"""

from __future__ import annotations

import asyncio
from math import floor

import pygame

from .audio import DEFAULT_SAMPLE_RATE, Audio
from .input import Input
from .scene import SceneManager

#: Never run more than this many simulation steps for a single frame.
MAX_STEPS_PER_FRAME = 4


def fit_window(size: tuple[int, int], virtual: tuple[int, int]) -> tuple[int, int]:
    """The largest whole multiple of the virtual screen that fits inside ``size``.

    ``fit_window((1000, 560), (320, 180))`` gives ``(960, 540)``: three pixels
    of screen per game pixel, so every pixel is drawn at the same size and the
    window never grows past what was asked for. Windows smaller than the
    virtual screen are left alone.
    """
    width, height = size
    vw, vh = virtual
    scale = min(width / vw, height / vh)
    if scale < 1.0:
        return width, height
    scale = max(1, floor(scale))
    return vw * scale, vh * scale


#: Actions every game starts with; override any of them with ``game.input.bind``.
DEFAULT_BINDINGS = {
    "left": (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
    "up": (pygame.K_UP, pygame.K_w),
    "down": (pygame.K_DOWN, pygame.K_s),
    "select": (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER),
    "back": (pygame.K_ESCAPE,),
}


class Game:
    def __init__(
        self,
        title: str = "DarkEngine",
        size: tuple[int, int] = (320, 180),
        window_size: tuple[int, int] | None = None,
        fps: int = 60,
        step: float = 1 / 60,
        audio: bool = True,
        icon: pygame.Surface | None = None,
        snap_window: bool = True,
    ) -> None:
        if not pygame.get_init():
            pygame.mixer.pre_init(DEFAULT_SAMPLE_RATE, -16, 2, 512)
            pygame.init()
        self.width, self.height = size
        self.fps = fps
        self.step = step
        #: Total simulated time in seconds.
        self.time = 0.0
        self.frame = 0
        self.alpha = 0.0
        self.running = False
        self.fullscreen = False
        self.snap_window = snap_window

        self.input = Input()
        for action, keys in DEFAULT_BINDINGS.items():
            self.input.bind(action, *keys)
        self.audio = Audio(enabled=audio)
        self.scenes = SceneManager(self)
        self.clock = pygame.time.Clock()

        self._windowed_size = window_size or self._default_window_size()
        self._accumulator = 0.0
        self._window: pygame.Surface | None = None
        self._scaled: pygame.Surface | None = None
        self._scale = 1.0
        self._dest = (0, 0, self.width, self.height)
        self._open_window()
        #: The virtual screen: draw everything here, ``present`` scales it to the window.
        self.canvas = pygame.Surface(size).convert()  # needs an open window for its pixel format
        pygame.display.set_caption(title)
        if icon is not None:
            pygame.display.set_icon(icon)

    # ------------------------------------------------------------------ loop

    def run(self, scene) -> None:
        """Run the loop with ``scene`` as the first scene until :meth:`quit` is called."""
        self.scenes.switch(scene)
        self.running = True
        while self.running:
            self._frame()

    async def run_async(self, scene) -> None:
        """Like :meth:`run`, but yields to the browser's event loop (for the web build)."""
        self.scenes.switch(scene)
        self.running = True
        while self.running:
            self._frame()
            await asyncio.sleep(0)

    def quit(self) -> None:
        """Stop the loop; :meth:`run` returns after the current frame."""
        self.running = False

    def _frame(self) -> None:
        elapsed = (self.clock.tick(self.fps) if self.fps else self.clock.tick()) / 1000.0
        self._pump_events()
        # A long stall (loading, window dragged) must not trigger a burst of catch-up steps.
        self._accumulator = min(self._accumulator + elapsed, self.step * MAX_STEPS_PER_FRAME)
        while self._accumulator >= self.step and self.running:  # quit() ends the frame's catch-up too
            self.scenes.update(self.step)
            self.input.end_step()
            self.time += self.step
            self._accumulator -= self.step
        self.alpha = self._accumulator / self.step
        self.scenes.draw(self.canvas)
        self.present()
        self.frame += 1

    def step_once(self) -> None:
        """Advance the simulation by exactly one step, ignoring real time (tests, replays)."""
        self._pump_events()
        self.scenes.update(self.step)
        self.input.end_step()
        self.time += self.step

    def draw_once(self) -> None:
        """Draw the current state and show it."""
        self.alpha = 0.0
        self.scenes.draw(self.canvas)
        self.present()

    # ---------------------------------------------------------------- window

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self._open_window()

    def window_to_virtual(self, pos: tuple[int, int]) -> tuple[float, float]:
        """Convert a window pixel position to virtual-screen coordinates."""
        ox, oy, width, height = self._dest
        return (pos[0] - ox) * self.width / width, (pos[1] - oy) * self.height / height

    def present(self) -> None:
        """Scale the virtual screen onto the window with crisp pixels and black borders."""
        window = pygame.display.get_surface()
        if window is not self._window:  # pygame replaced the surface (window resized)
            self._set_window(window)
        ox, oy, width, height = self._dest
        window.fill((0, 0, 0))
        if self._scaled is None:
            window.blit(self.canvas, (ox, oy))
        else:
            pygame.transform.scale(self.canvas, (width, height), self._scaled)
            window.blit(self._scaled, (ox, oy))
        pygame.display.flip()

    def screenshot(self, path: str | None = None) -> pygame.Surface:
        """A copy of the virtual screen; saved to ``path`` (PNG) when given."""
        if path is None:
            return self.canvas.copy()
        pygame.image.save(self.canvas, path)
        return self.canvas

    def _default_window_size(self) -> tuple[int, int]:
        """The largest whole multiple of the virtual screen that fits the desktop."""
        try:
            desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
        except (pygame.error, IndexError):
            desktop_w, desktop_h = 1280, 720
        scale = max(1, min(floor(desktop_w * 0.98 / self.width), floor(desktop_h * 0.86 / self.height)))
        return self.width * scale, self.height * scale

    def _open_window(self) -> None:
        flags = pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE
        size = (0, 0) if self.fullscreen else self._windowed_size
        self._set_window(pygame.display.set_mode(size, flags))

    def _set_window(self, window: pygame.Surface) -> None:
        self._window = window
        win_w, win_h = window.get_size()
        scale = min(win_w / self.width, win_h / self.height)
        self._scale = max(1, floor(scale)) if scale >= 1.0 else scale
        width = max(1, round(self.width * self._scale))
        height = max(1, round(self.height * self._scale))
        self._dest = ((win_w - width) // 2, (win_h - height) // 2, width, height)
        self._scaled = pygame.Surface((width, height)).convert() if self._scale != 1.0 else None

    # ---------------------------------------------------------------- events

    def _pump_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.KEYDOWN:
                self.input.press(event.key)
            elif event.type == pygame.KEYUP:
                self.input.release(event.key)
            elif event.type == pygame.MOUSEMOTION:
                self.input.move_pointer(*self.window_to_virtual(event.pos))
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.input.move_pointer(*self.window_to_virtual(event.pos))
                self.input.press_pointer()
            elif event.type == pygame.MOUSEBUTTONUP:
                self.input.release_pointer()
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.input.release_all()
            elif event.type == pygame.WINDOWRESIZED and not self.fullscreen:
                self._resized(event.width, event.height)
            self.scenes.handle_event(event)

    def _resized(self, width: int, height: int) -> None:
        if self.snap_window and pygame.display.get_surface().get_size() != fit_window((width, height), (self.width, self.height)):
            self._windowed_size = fit_window((width, height), (self.width, self.height))
            self._open_window()
        else:
            self._windowed_size = (width, height)
            self._set_window(pygame.display.get_surface())
