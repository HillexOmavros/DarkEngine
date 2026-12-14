"""Both translations are complete, readable by the pixel font and fit on screen."""

import pytest

from darkengine.font import default_font
from game import i18n

#: Strings the screens draw at double size.
DRAWN_LARGE = ("title", "paused", "game_over", "victory")


def lines(table):
    for key, value in table.items():
        for text in (value if isinstance(value, list) else [value]):
            yield key, text


def test_both_languages_say_the_same_things():
    assert set(i18n.STRINGS) == {"en", "ru"}
    assert set(i18n.STRINGS["en"]) == set(i18n.STRINGS["ru"])
    for table in i18n.STRINGS.values():
        assert all(table.values())
        assert len(table["floor_names"]) == 3


@pytest.mark.parametrize("language", ["en", "ru"])
def test_every_string_fits_the_screen_in_the_pixel_font(language):
    font = default_font()
    for key, text in lines(i18n.STRINGS[language]):
        assert not font.missing(text), (key, text)
        assert font.width(text, 2 if key in DRAWN_LARGE else 1) <= 316, (key, text)


def test_lookups_follow_the_language_and_fall_back():
    i18n.set_language("ru")
    assert i18n.t("start") == "СПУСТИТЬСЯ"
    i18n.set_language("en")
    assert i18n.t("start") == "DESCEND"
    assert i18n.t("no_such_key") == "no_such_key"


def test_an_unknown_language_changes_nothing():
    i18n.set_language("en")
    i18n.set_language("xx")
    assert i18n.language() == "en"


def test_floor_names_run_out_quietly():
    names = [i18n.floor_name(index) for index in range(5)]
    assert names == ["THE CATACOMBS", "THE HALLS", "THE LORD'S LAIR", "", ""]


@pytest.mark.parametrize("environment, expected", [
    ({}, "en"),
    ({"LANG": "ru_RU.UTF-8"}, "ru"),
    ({"LC_ALL": "de_DE.UTF-8"}, "en"),
    ({"LANGUAGE": "ru:en_US"}, "ru"),
    ({"LANGUAGE": "en_US:ru"}, "en"),
    ({"LANG": "C.UTF-8"}, "en"),
])
def test_the_system_language_is_read_from_the_environment(monkeypatch, environment, expected):
    monkeypatch.setattr(i18n.sys, "platform", "linux")  # Windows asks the system, not the variables
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(name, raising=False)
    for name, value in environment.items():
        monkeypatch.setenv(name, value)
    assert i18n.system_language() == expected
