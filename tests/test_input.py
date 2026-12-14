import pytest

from darkengine.input import Input


@pytest.fixture
def inp():
    i = Input()
    i.bind("left", "LEFT", "A")
    i.bind("right", "RIGHT", "D")
    i.bind("jump", "SPACE")
    i.bind("pause", "ESC")
    return i


def test_press_hold_release(inp):
    inp.press("SPACE")
    assert inp.held("jump") and inp.pressed("jump")
    inp.end_step()
    assert inp.held("jump") and not inp.pressed("jump")
    inp.release("SPACE")
    assert not inp.held("jump") and inp.released("jump")
    inp.end_step()
    assert not inp.released("jump")


def test_second_key_of_action_counts(inp):
    inp.press("A")
    assert inp.held("left") and inp.pressed("left")
    inp.press("LEFT")
    inp.release("A")
    assert inp.held("left")  # the other key is still down


def test_axis_and_press_once(inp):
    assert inp.axis("left", "right") == 0
    inp.press("LEFT")
    assert inp.axis("left", "right") == -1
    inp.press("RIGHT")
    assert inp.axis("left", "right") == 0  # both cancel out
    inp.release("LEFT")
    assert inp.axis("left", "right") == 1
    assert inp.any_pressed()


def test_repeated_press_only_counts_once(inp):
    inp.press("ESC")
    inp.end_step()
    inp.press("ESC")  # key was never released: not a new press
    assert not inp.pressed("pause")
    inp.release("ESC")
    inp.end_step()
    inp.press("ESC")
    assert inp.pressed("pause")


def test_bindings_and_errors(inp):
    assert inp.keys_for("jump") == ("SPACE",)
    assert inp.bound_keys({"jump"}) == {"SPACE"}
    assert "ESC" in inp.bound_keys()
    with pytest.raises(KeyError):
        inp.held("missing")
    with pytest.raises(ValueError):
        inp.bind("empty")


def test_release_all_and_pointer():
    inp = Input()
    inp.bind("jump", "SPACE")
    inp.press("SPACE")
    inp.press_pointer()
    inp.move_pointer(12, 34)
    inp.release_all()
    inp.end_step()
    assert not inp.held("jump")
    assert inp.pointer == (12.0, 34.0)
    inp.press_pointer()
    inp.end_step()
    inp.release_pointer()
    inp.end_step()
    assert not inp.pointer_down
