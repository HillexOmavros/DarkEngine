"""Pytest configuration: dummy SDL drivers and the repo root on sys.path."""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import pytest


@pytest.fixture(scope="session", autouse=True)
def pygame_session():
    """One pygame session with a small window for the whole test run."""
    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((128, 96))
    yield
    try:
        pygame.display.quit()
        pygame.quit()
    except pygame.error:
        pass
