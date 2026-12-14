import pygame
import pytest

from darkengine.sprites import Animation, flip, pixel_art, pixel_art_frames, recolor, scale

PALETTE = {"R": (220, 40, 60), "W": (255, 255, 255)}


@pytest.fixture(scope="module")
def heart():
    return pixel_art(
        [
            ".RR..RR.",
            "RWRRRRRR",
            "RRRRRRRR",
            ".RRRRRR.",
            "..RRRR..",
            "...RR...",
        ],
        PALETTE,
    )


def test_pixel_art_pixels(heart):
    assert heart.get_size() == (8, 6)
    assert heart.get_at((1, 0)) == (220, 40, 60, 255)
    assert heart.get_at((0, 0)) == (0, 0, 0, 0)  # '.' is transparent
    assert heart.get_at((1, 1)) == (255, 255, 255, 255)  # the white gleam


def test_pixel_art_errors():
    with pytest.raises(ValueError, match="at least one row"):
        pixel_art([], PALETTE)
    with pytest.raises(ValueError, match="same length"):
        pixel_art(["RR", "R"], PALETTE)
    with pytest.raises(ValueError, match="unknown palette character"):
        pixel_art(["X"], PALETTE)
    # '.' and ' ' are transparent even when they are not in the palette
    assert pixel_art([". R"], PALETTE).get_size() == (3, 1)


def test_none_palette_entry_is_transparent():
    art = pixel_art(["AY"], {"A": (10, 20, 30), "Y": None})
    assert art.get_at((0, 0)) == (10, 20, 30, 255)
    assert art.get_at((1, 0)) == (0, 0, 0, 0)


def test_frames_split():
    frames = pixel_art_frames(["RRBBRRBB"], {"R": (255, 0, 0), "B": (0, 0, 255)}, 2)
    assert [f.get_size() for f in frames] == [(2, 1)] * 4
    assert frames[0].get_at((0, 0)) == (255, 0, 0, 255)
    assert frames[1].get_at((0, 0)) == (0, 0, 255, 255)
    with pytest.raises(ValueError, match="multiple"):
        pixel_art_frames(["RRR"], {"R": (1, 2, 3)}, 2)


def test_animation_loop_and_done():
    frames = pixel_art_frames(["ABCD"], {"A": (1, 1, 1), "B": (2, 2, 2), "C": (3, 3, 3), "D": (4, 4, 4)}, 1)
    assert len(frames) == 4
    looping = Animation(frames, fps=10)
    looping.update(0.35)
    assert looping.index == 3
    looping.update(0.1)
    assert looping.index == 0  # wrapped
    assert not looping.done
    once = Animation(frames, fps=10, loop=False)
    once.update(0.25)
    assert once.index == 2 and not once.done
    once.update(0.15)
    assert once.index == 3 and once.done
    once.update(0.5)
    assert once.index == 3  # stays on the last frame
    once.reset()
    assert once.index == 0 and not once.done
    with pytest.raises(ValueError):
        Animation([], fps=1)
    with pytest.raises(ValueError):
        Animation(frames, fps=0)


def test_flip_and_scale(heart):
    mirrored = flip(heart, horizontal=True)
    assert mirrored.get_size() == heart.get_size()
    assert mirrored.get_at((6, 1)) == heart.get_at((1, 1))  # x is mirrored
    assert flip(heart).get_at((1, 0)) == heart.get_at((1, 0))  # no-op flip copies
    big = scale(heart, 3)
    assert big.get_size() == (24, 18)
    assert big.get_at((3, 6)) == (220, 40, 60, 255)
    assert scale(heart, 1) is not heart and scale(heart, 1).get_size() == heart.get_size()
    with pytest.raises(ValueError):
        scale(heart, 0)


def test_recolor():
    art = pixel_art(["RB"], {"R": (255, 0, 0), "B": (0, 0, 255)})
    painted = recolor(art, {(255, 0, 0): (0, 255, 0)})
    assert painted.get_at((0, 0)) == (0, 255, 0, 255)
    assert painted.get_at((1, 0)) == (0, 0, 255, 255)  # untouched
    assert art.get_at((0, 0)) == (255, 0, 0, 255)  # the original is intact
