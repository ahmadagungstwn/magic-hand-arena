from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import hypot
from typing import Deque, Iterable, Tuple

import numpy as np


Point = Tuple[float, float]


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def distance(a: Point, b: Point) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


def normalize(vec: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vec)
    if norm < 1e-6:
        return np.zeros_like(vec, dtype=np.float32)
    return vec / norm


def smooth_points(points: Iterable[Point]) -> Point:
    points = list(points)
    if not points:
        return 0.0, 0.0
    arr = np.asarray(points, dtype=np.float32)
    mean = arr.mean(axis=0)
    return float(mean[0]), float(mean[1])


@dataclass
class EMA2D:
    alpha: float = 0.35
    _value: np.ndarray | None = None

    def update(self, point: Point) -> Point:
        p = np.array([point[0], point[1]], dtype=np.float32)
        if self._value is None:
            self._value = p
        else:
            self._value = self.alpha * p + (1.0 - self.alpha) * self._value
        return float(self._value[0]), float(self._value[1])

    @property
    def value(self) -> Point | None:
        if self._value is None:
            return None
        return float(self._value[0]), float(self._value[1])


class RingBuffer:
    def __init__(self, size: int) -> None:
        self._buf: Deque[float] = deque(maxlen=size)

    def push(self, value: float) -> None:
        self._buf.append(value)

    def average(self) -> float:
        if not self._buf:
            return 0.0
        return float(sum(self._buf) / len(self._buf))

    def values(self) -> list[float]:
        return list(self._buf)
