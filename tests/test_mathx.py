import pytest

from darkengine import mathx


def test_clamp_and_sign():
    assert mathx.clamp(5, 0, 3) == 3
    assert mathx.clamp(-1, 0, 3) == 0
    assert mathx.clamp(2, 0, 3) == 2
    assert (mathx.sign(-0.5), mathx.sign(0), mathx.sign(9)) == (-1, 0, 1)


def test_lerp_roundtrip():
    assert mathx.lerp(10, 20, 0.25) == 12.5
    assert mathx.inverse_lerp(10, 20, 17) == pytest.approx(0.7)
    assert mathx.inverse_lerp(5, 5, 5) == 0.0


def test_approach_never_overshoots():
    assert mathx.approach(0, 10, 3) == 3
    assert mathx.approach(9, 10, 3) == 10
    assert mathx.approach(10, 4, 3) == 7
    assert mathx.approach(5, 5, 3) == 5


def test_easings_stay_in_range():
    for t in (-0.5, 0.0, 0.25, 0.5, 0.75, 1.0, 1.5):
        for ease in (mathx.smoothstep, mathx.ease_out_quad, mathx.ease_out_cubic, mathx.ease_out_back):
            assert -1e-9 <= ease(t) <= 1.3, (ease, t)
        assert mathx.smoothstep(0.0) == 0.0 and mathx.smoothstep(1.0) == 1.0


def test_ping_pong_wave():
    assert mathx.ping_pong(0.0, 2.0) == 0.0
    assert mathx.ping_pong(1.0, 2.0) == pytest.approx(1.0)
    assert mathx.ping_pong(2.0, 2.0) == pytest.approx(0.0)
    assert mathx.ping_pong(3.0, 2.0) == pytest.approx(1.0)
