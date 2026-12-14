"""DarkEngine: a small 2D platformer engine on top of pygame.

It gives you the parts every platformer needs and stays out of the way:

* :class:`Game` — the window, a fixed-timestep loop, input and scenes;
* :class:`Scene` / :class:`SceneManager` — title screens, levels, pause menus;
* :class:`TileMap` — levels written as ASCII text, with collision queries;
* :class:`World` / :class:`Body` — AABB physics with one-way and moving platforms;
* :class:`Camera` — smooth following, clamping and screen shake;
* :func:`pixel_art` / :class:`Animation` — sprites from text, no image files;
* :func:`draw_text` — a 5x7 pixel font with Latin and Cyrillic letters;
* :class:`Particles` — dust, sparks, blood;
* :class:`Audio` — sound effects and music synthesised from numbers;
* :class:`Menu`, :class:`Storage` — the boring bits.

A complete game in a dozen lines::

    from darkengine import Game, Scene, draw_text

    class Hello(Scene):
        def draw(self, surface):
            surface.fill((24, 20, 37))
            draw_text(surface, "HELLO, DUNGEON", (160, 86), (255, 255, 255), align="center")

    Game("Hello", size=(320, 180)).run(Hello)
"""

__version__ = "0.1.0"

from .app import Game, fit_window
from .audio import (
    Audio,
    Song,
    Track,
    delay,
    gain,
    mix,
    noise,
    normalize,
    note_frequency,
    note_number,
    pattern_events,
    render_song,
    silence,
    to_wav_bytes,
    tone,
)
from .camera import Camera
from .font import Color, PixelFont, default_font, draw_text, text_width
from .input import Input
from .mathx import approach, clamp, ease_out_back, ease_out_cubic, ease_out_quad, lerp, ping_pong, sign, smoothstep
from .particles import Particles
from .physics import Body, Rect, Solid, TileCollider, World
from .scene import Scene, SceneManager
from .sprites import Animation, flip, pixel_art, pixel_art_frames, recolor, scale
from .storage import Storage, user_data_dir
from .tilemap import Marker, Tile, TileMap
from .ui import Menu, draw_box, shade

__all__ = [
    "Animation",
    "Audio",
    "Body",
    "Camera",
    "Color",
    "Game",
    "Input",
    "Marker",
    "Menu",
    "Particles",
    "PixelFont",
    "Rect",
    "Scene",
    "SceneManager",
    "Solid",
    "Song",
    "Storage",
    "Tile",
    "TileCollider",
    "TileMap",
    "Track",
    "World",
    "__version__",
    "approach",
    "clamp",
    "default_font",
    "delay",
    "draw_box",
    "draw_text",
    "ease_out_back",
    "ease_out_cubic",
    "ease_out_quad",
    "fit_window",
    "flip",
    "gain",
    "lerp",
    "mix",
    "noise",
    "normalize",
    "note_frequency",
    "note_number",
    "pattern_events",
    "ping_pong",
    "pixel_art",
    "pixel_art_frames",
    "recolor",
    "render_song",
    "scale",
    "shade",
    "sign",
    "silence",
    "smoothstep",
    "text_width",
    "to_wav_bytes",
    "tone",
    "user_data_dir",
]
