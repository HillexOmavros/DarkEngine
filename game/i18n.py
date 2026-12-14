"""All user-facing strings, in Russian and English.

``t("key")`` returns the string in the current language. Unknown keys come
back unchanged, which makes a missing translation easy to spot on screen.
"""

import ctypes
import os
import sys

LANGUAGE_KEY = "language"

#: Windows language identifiers, for systems that do not speak through the environment.
_WINDOWS_LANGUAGES = {0x19: "ru"}

STRINGS = {
    "en": {
        "title": "DUNGEON KNIGHT",
        "subtitle": "A DARKENGINE ADVENTURE",
        "start": "DESCEND",
        "language": "LANGUAGE: ENGLISH",
        "quit": "QUIT",
        "controls_move": "ARROWS/WASD: MOVE   SPACE: JUMP",
        "controls_fight": "X/J: SWORD   DOWN+JUMP: DROP   ESC: PAUSE",
        "controls_extra": "F11: FULLSCREEN   M: MUTE",
        "best": "BEST",
        "score": "SCORE",
        "time": "TIME",
        "deaths": "DEATHS",
        "paused": "PAUSED",
        "resume": "RESUME",
        "restart": "RESTART FLOOR",
        "to_title": "TO TITLE",
        "game_over": "YOU DIED",
        "retry": "TRY AGAIN",
        "victory": "DUNGEON CLEARED!",
        "to_be_continued": "THANKS FOR PLAYING",
        "floor": "FLOOR",
        "floor_names": ["THE CATACOMBS", "THE HALLS", "THE LORD'S LAIR"],
        "floor_cleared": "FLOOR CLEARED",
        "muted": "SOUND OFF (M)",
        "hint_sword": "X OR J: SWING YOUR SWORD",
        "hint_key": "FIND THE KEY TO THE LOCKED DOOR",
        "hint_key_found": "A KEY! NOW FIND ITS DOOR",
        "hint_locked": "LOCKED. YOU NEED A KEY",
        "hint_checkpoint": "CHECKPOINT LIT",
        "hint_boss": "DEFEAT THE DUNGEON LORD",
        "hint_exit_open": "THE WAY DOWN IS OPEN",
    },
    "ru": {
        "title": "РЫЦАРЬ ПОДЗЕМЕЛЬЯ",
        "subtitle": "ПРИКЛЮЧЕНИЕ НА DARKENGINE",
        "start": "СПУСТИТЬСЯ",
        "language": "ЯЗЫК: РУССКИЙ",
        "quit": "ВЫХОД",
        "controls_move": "СТРЕЛКИ/WASD: БЕГ   ПРОБЕЛ: ПРЫЖОК",
        "controls_fight": "X/J: МЕЧ   ВНИЗ+ПРЫЖОК: ВНИЗ   ESC: ПАУЗА",
        "controls_extra": "F11: ЭКРАН   M: ЗВУК",
        "best": "РЕКОРД",
        "score": "СЧЁТ",
        "time": "ВРЕМЯ",
        "deaths": "СМЕРТЕЙ",
        "paused": "ПАУЗА",
        "resume": "ПРОДОЛЖИТЬ",
        "restart": "ЗАНОВО ЭТАЖ",
        "to_title": "В МЕНЮ",
        "game_over": "ВЫ ПОГИБЛИ",
        "retry": "ЕЩЁ РАЗ",
        "victory": "ПОДЗЕМЕЛЬЕ ОЧИЩЕНО!",
        "to_be_continued": "СПАСИБО ЗА ИГРУ",
        "floor": "ЭТАЖ",
        "floor_names": ["КАТАКОМБЫ", "ЗАЛЫ", "ЛОГОВО ЛОРДА"],
        "floor_cleared": "ЭТАЖ ПРОЙДЕН",
        "muted": "ЗВУК ВЫКЛ (M)",
        "hint_sword": "X ИЛИ J: УДАР МЕЧОМ",
        "hint_key": "НАЙДИ КЛЮЧ ОТ ЗАПЕРТОЙ ДВЕРИ",
        "hint_key_found": "КЛЮЧ! ТЕПЕРЬ НАЙДИ ЕГО ДВЕРЬ",
        "hint_locked": "ЗАПЕРТО. НУЖЕН КЛЮЧ",
        "hint_checkpoint": "КОНТРОЛЬНАЯ ТОЧКА ЗАЖЖЕНА",
        "hint_boss": "ОДОЛЕЙ ЛОРДА ПОДЗЕМЕЛЬЯ",
        "hint_exit_open": "ПУТЬ ВНИЗ ОТКРЫТ",
    },
}

_current = "en"


def set_language(language: str) -> None:
    """Switch every later ``t()`` lookup: ``"ru"`` or ``"en"``."""
    global _current
    if language in STRINGS:
        _current = language


def language() -> str:
    return _current


def t(key: str) -> str:
    """The string for ``key`` in the current language (English as a fallback)."""
    table = STRINGS[_current]
    return table.get(key, STRINGS["en"].get(key, key))


def floor_name(index: int) -> str:
    names = t("floor_names")
    return names[index] if 0 <= index < len(names) else ""


def _language_tag(code: str) -> str:
    """``ru_RU.UTF-8``, ``ru-RU`` and ``ru:en`` all give ``ru``."""
    return code.lower().replace("-", "_").split("_")[0].split(".")[0].split(":")[0]


def system_language() -> str:
    """The language of the operating system, if the game has it, otherwise English."""
    if sys.platform == "win32":
        code = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        if code in _WINDOWS_LANGUAGES:
            return _WINDOWS_LANGUAGES[code]
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        tag = _language_tag(os.environ.get(name, ""))
        if tag in STRINGS:
            return tag
    return "en"
