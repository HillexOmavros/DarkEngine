"""Fixtures for the game tests: a private save file and English UI."""

import pytest

from game import i18n
from support import Rig


@pytest.fixture(autouse=True)
def english():
    """The UI language is a global: pin it to English for the test and put it back after."""
    previous = i18n.language()
    i18n.set_language("en")
    yield
    i18n.set_language(previous)


@pytest.fixture
def rig(tmp_path):
    rig = Rig(tmp_path)
    yield rig
    rig.pad.clear()
