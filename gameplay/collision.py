from __future__ import annotations

from math import hypot
from typing import Iterable


def circles_collide(a_pos: tuple[float, float], a_r: float, b_pos: tuple[float, float], b_r: float) -> bool:
    return hypot(a_pos[0] - b_pos[0], a_pos[1] - b_pos[1]) <= (a_r + b_r)


def nearest_target(
    origin: tuple[float, float], targets: Iterable[object], max_distance: float
) -> object | None:
    best = None
    best_d = max_distance
    for target in targets:
        if not getattr(target, "alive", False):
            continue
        d = hypot(origin[0] - target.x, origin[1] - target.y)
        if d < best_d:
            best = target
            best_d = d
    return best
