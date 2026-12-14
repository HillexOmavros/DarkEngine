"""Dungeon Knight: entry point.

Run with ``python main.py`` (or ``python -m game``) from the repository root.
"""

import pygame

from darkengine import Game, pixel_art, scale
from darkengine.storage import Storage

from . import settings
from .assets import KNIGHT_TOP, LEGS_IDLE, PALETTE, Assets
from .levels import FLOORS
from .menus import Session, TitleScene


def create_game(storage: Storage | None = None) -> tuple[Game, Session, Assets]:
    """Build the game objects without starting the loop (used by tests and tools).

    ``storage`` replaces the player's save file, so tests never touch it.
    """
    game = Game(settings.TITLE, size=settings.VIRTUAL_SIZE)
    game.input.bind("jump", pygame.K_SPACE, pygame.K_UP, pygame.K_w, pygame.K_z)
    game.input.bind("attack", pygame.K_x, pygame.K_j, pygame.K_k)
    game.input.bind("pause", pygame.K_ESCAPE, pygame.K_p)
    game.input.bind("mute", pygame.K_m)
    game.input.bind("fullscreen", pygame.K_F11)
    pygame.display.set_icon(scale(pixel_art(KNIGHT_TOP + LEGS_IDLE, PALETTE), 4))
    session = Session(storage or Storage("DungeonKnight"), FLOORS)
    return game, session, Assets(game.audio)


def main() -> None:
    game, session, assets = create_game()
    try:
        game.run(TitleScene(game, session, assets))
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
