import pygame
import pytest

import darkengine.font as font_module
from darkengine.font import PixelFont, draw_text, text_width


@pytest.fixture(scope="module")
def font():
    return PixelFont()


def test_every_glyph_has_the_right_shape(font):
    assert len(font.characters) >= 100  # Latin + Cyrillic + digits + symbols
    assert font.width("HELLO") == 5 * 6 - 1
    assert font.width("A") == 5
    assert font.width("AB") == 11
    assert font.width("A\nBB") == 11  # the longest line counts
    assert font.line_height == 8
    assert font.width("", 3) == 0


def test_the_alphabets_are_complete(font):
    assert font.missing("ABCDEFGHIJKLMNOPQRSTUVWXYZ") == set()
    assert font.missing("0123456789") == set()
    assert font.missing("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ") == set()


def test_case_folding_and_fallback(font):
    assert font.has("a") and font.has("A") and font.has(" ") and not font.has("Ω")
    assert font.missing("Привет, МИР!") == set()
    assert font.missing("Ωx") == {"Ω"}
    unknown = font.glyph("Ω", (255, 255, 255))
    assert unknown.get_size() == (5, 7)
    assert unknown.get_at((2, 0)) == font.glyph("?", (255, 255, 255)).get_at((2, 0))


def test_render_is_cached(font):
    first = font.render("CACHE", (10, 200, 30))
    again = font.render("cache", (10, 200, 30))  # case-folded to the same key
    assert first is again
    other = font.render("CACHE", (10, 200, 31))
    assert other is not first
    assert first.get_size() == (font.width("CACHE"), 7)


def test_render_rejects_newlines_and_bad_scale(font):
    with pytest.raises(ValueError, match="one line"):
        font.render("A\nB", (0, 0, 0))
    with pytest.raises(ValueError, match="scale"):
        font.render("A", (0, 0, 0), scale=0)


def test_render_shadow_pad(font):
    plain = font.render("GO", (255, 255, 255))
    shadowed = font.render("GO", (255, 255, 255), shadow=(0, 0, 0))
    assert shadowed.get_size() == (plain.get_width() + 1, plain.get_height() + 1)


def test_draw_alignment_and_rect(font):
    screen = pygame.Surface((320, 180))
    rect = font.draw(screen, "LEFT", (0, 0), (255, 255, 255))
    assert (rect.x, rect.y, rect.width) == (0, 0, font.width("LEFT"))
    rect = font.draw(screen, "CENTER", (160, 10), (255, 255, 255), align="center")
    assert rect.centerx == 160
    rect = font.draw(screen, "RIGHT", (320, 20), (255, 255, 255), align="right")
    assert rect.right == 320  # pos[0] is the right edge
    with pytest.raises(ValueError, match="alignment"):
        font.draw(screen, "X", (0, 0), (255, 255, 255), align="middle")


def test_draw_multiline_and_scale(font):
    screen = pygame.Surface((320, 180))
    rect = font.draw(screen, "AAA\nB", (10, 10), (255, 255, 255), scale=2)
    assert rect.width == font.width("AAA", 2)
    assert rect.height == 2 * font.line_height * 2 - 2  # two rows, minus the trailing spacing
    top = font.draw(screen, "A", (0, 0), (255, 0, 0))
    bottom = font.draw(screen, "A", (0, font.line_height), (0, 255, 0))
    assert bottom.y == top.y + font.line_height


def test_draw_paints_known_pixels(font):
    screen = pygame.Surface((64, 16))
    font.draw(screen, "L", (0, 0), (255, 0, 0))
    assert screen.get_at((0, 0))[:3] == (255, 0, 0)  # L's stem
    assert screen.get_at((4, 6))[:3] == (255, 0, 0)  # ...and its foot
    assert screen.get_at((2, 2))[:3] == (0, 0, 0)  # the gap inside L


def test_custom_glyphs_validated():
    tiny = PixelFont(
        {
            "A": ".###. #...# #...# ##### #...# #...# #...#",
            "?": "####. #...# #...# ####. #...# #...# ####.",
        }
    )
    assert tiny.characters == ["A", "?"]
    assert tiny.width("A") == 5
    with pytest.raises(ValueError, match="5x7"):
        PixelFont({"A": "## ##"})
    with pytest.raises(ValueError, match="fallback"):
        PixelFont({"A": ".###. #...# #...# ##### #...# #...# #...#"})


def test_module_level_helpers():
    assert text_width("AB") == 11
    screen = pygame.Surface((32, 16))
    rect = draw_text(screen, "OK", (16, 4), (255, 255, 255), align="center")
    assert rect.centerx == 16


def test_cache_clears_when_full(font):
    original = font_module.CACHE_LIMIT
    try:
        font_module.CACHE_LIMIT = 8
        for number in range(20):
            font.render(f"N{number}", (255, 255, 255))
        assert len(font._text_cache) <= 8
    finally:
        font_module.CACHE_LIMIT = original
