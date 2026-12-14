"""Small numeric helpers used across the engine."""

from __future__ import annotations

import math


def clamp(value: float, low: float, high: float) -> float:
    """Limit ``value`` to the ``[low, high]`` range."""
    return low if value < low else high if value > high else value


def lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation: ``t=0`` gives ``a``, ``t=1`` gives ``b``."""
    return a + (b - a) * t


def inverse_lerp(a: float, b: float, value: float) -> float:
    """Where ``value`` sits between ``a`` and ``b``, as 0..1 (0 if ``a == b``)."""
    return 0.0 if a == b else (value - a) / (b - a)


def approach(value: float, target: float, amount: float) -> float:
    """Move ``value`` towards ``target`` by at most ``amount`` without overshooting."""
    if value < target:
        return min(value + amount, target)
    return max(value - amount, target)


def sign(value: float) -> int:
    """``-1``, ``0`` or ``1``."""
    return (value > 0) - (value < 0)


def smoothstep(t: float) -> float:
    """Ease 0..1 in and out (cubic Hermite)."""
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_quad(t: float) -> float:
    """Fast start, slow finish."""
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) * (1.0 - t)


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float, overshoot: float = 1.7) -> float:
    """Goes slightly past 1 and comes back; good for pop-in animations."""
    t = clamp(t, 0.0, 1.0)
    return 1.0 + (overshoot + 1.0) * (t - 1.0) ** 3 + overshoot * (t - 1.0) ** 2


def ping_pong(t: float, period: float) -> float:
    """Triangle wave that goes 0 -> 1 -> 0 over ``period`` seconds and repeats."""
    phase = (t / period) % 1.0
    return 2.0 * phase if phase < 0.5 else 2.0 - 2.0 * phase
