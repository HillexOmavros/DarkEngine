import pygame
import pytest

from darkengine.ui import Menu, draw_box, shade


@pytest.fixture
def screen():
    surface = pygame.Surface((320, 180))
    surface.fill((20, 24, 40))
    return surface


@pytest.fixture
def inp():
    from darkengine.input import Input

    i = Input()
    i.bind("up", "UP")
    i.bind("down", "DOWN")
    i.bind("select", "ENTER")
    i.bind("left", "LEFT")
    i.bind("right", "RIGHT")
    return i


def test_keyboard_navigation(inp):
    menu = Menu(["START", "LOAD", "OPTIONS", "QUIT"])
    menu.update(inp, 10, 10)
    assert menu.index == 0
    inp.press("DOWN")
    menu.update(inp, 10, 10)
    inp.end_step()
    assert menu.index == 1
    inp.release("DOWN")
    inp.press("UP")
    menu.update(inp, 10, 10)
    inp.end_step()
    assert menu.index == 0
    inp.release("UP")
    inp.press("UP")  # wraps upwards to the last item
    menu.update(inp, 10, 10)
    inp.end_step()
    assert menu.index == 3


def test_selection_returns_once(inp):
    menu = Menu(["A", "B"])
    menu.update(inp, 0, 0)
    inp.press("ENTER")
    assert menu.update(inp, 0, 0) == 0
    inp.release("ENTER")
    inp.end_step()
    assert menu.update(inp, 0, 0) is None  # no new press, no repeat


def test_disabled_items_are_skipped(inp):
    menu = Menu(["A", "B", "C", "D"])
    menu.disabled = {1, 2}
    inp.press("DOWN")
    menu.update(inp, 0, 0)
    inp.end_step()
    assert menu.index == 3  # jumped over the disabled pair
    inp.release("DOWN")
    inp.press("UP")
    menu.update(inp, 0, 0)
    inp.end_step()
    assert menu.index == 0
    inp.release("UP")
    inp.press("ENTER")
    menu.disabled = {0}
    assert menu.update(inp, 0, 0) is None  # cannot select a disabled item
    inp.end_step()
    all_off = Menu(["X", "Y"])
    all_off.disabled = {0, 1}
    all_off.update(inp, 0, 0)  # nothing to move to: must not crash
    assert all_off.index == 0


def test_set_items(inp):
    menu = Menu(["A", "B"])
    menu.set_items(["NEW", "OLD", "X"], index=2)
    assert menu.items == ["NEW", "OLD", "X"] and menu.index == 2
    menu.set_items(["ONE"])
    assert menu.index == 0


def test_mouse_selection(screen, inp):
    menu = Menu(["ONE", "TWO", "THREE"])
    menu.draw(screen, 20, 40)  # remembers the hit boxes
    step = menu.step
    inp.move_pointer(25, 40 + step + 2)  # over "TWO"
    menu.update(inp, 20, 40)
    assert menu.index == 1  # hover moves the selection
    inp.press_pointer()
    assert menu.update(inp, 20, 40) == 1  # click selects
    inp.release_pointer()
    inp.end_step()


def test_draw_paints_cursor_and_colors(screen):
    menu = Menu(["GO", "STOP"], shadow=(0, 0, 0))
    menu.draw(screen, 20, 10)
    assert screen.get_at((21, 10))[:3] == (255, 220, 96)  # selected color
    assert screen.get_at((21, 10 + menu.step))[:3] == (255, 255, 255)  # normal color
    assert screen.get_at((9, 10))[:3] == (255, 220, 96)  # the '>' cursor
    menu.index = 1
    menu.draw(screen, 20, 10)
    assert screen.get_at((21, 10 + menu.step))[:3] == (255, 220, 96)


def test_on_move_callback(inp):
    calls = []
    menu = Menu(["A", "B", "C"], on_move=lambda: calls.append(menu.index))
    inp.press("DOWN")
    menu.update(inp, 0, 0)
    inp.release("DOWN")
    inp.press("DOWN")
    menu.update(inp, 0, 0)
    assert calls == [1, 2]


def test_shade_and_box(screen):
    shade(screen, (0, 0, 0), alpha=120)
    assert screen.get_at((300, 170))[:3] == (10, 12, 21)  # 20,24,40 dimmed to ~53%
    draw_box(screen, (0, 0, 4, 4), fill=(255, 255, 255), border=(255, 0, 0), width=1)
    assert screen.get_at((1, 1))[:3] == (255, 255, 255)
    assert screen.get_at((0, 0))[:3] == (255, 0, 0)
    draw_box(screen, (10, 10, 5, 5), border=(0, 255, 0))
    assert screen.get_at((10, 12))[:3] == (0, 255, 0)
    assert screen.get_at((12, 12))[:3] == (10, 12, 21)  # inside stays unfilled
