from __future__ import annotations

from dataclasses import dataclass
from math import cos, sin
from random import random, uniform
from typing import Iterable, Tuple

import cv2
import numpy as np

import config
from core.tracker import HandData


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    size: int
    color: Tuple[int, int, int]


@dataclass
class Impact:
    x: float
    y: float
    life: float
    radius: float
    color: Tuple[int, int, int]


class VisualFX:
    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.impacts: list[Impact] = []
        self.shake_amount = 0.0

    def spawn_burst(
        self, x: float, y: float, color: Tuple[int, int, int], count: int = 16, speed: float = 260.0
    ) -> None:
        for _ in range(count):
            if len(self.particles) >= config.MAX_PARTICLES:
                break
            angle = uniform(0.0, 6.28318)
            mag = uniform(speed * 0.2, speed)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=cos(angle) * mag,
                    vy=sin(angle) * mag,
                    life=uniform(0.25, 0.7),
                    size=int(uniform(1, 4)),
                    color=color,
                )
            )

    def spawn_impact(
        self, x: float, y: float, color: Tuple[int, int, int], radius: float = 24.0
    ) -> None:
        self.impacts.append(Impact(x=x, y=y, life=0.22, radius=radius, color=color))
        self.shake_amount = max(self.shake_amount, 5.0)

    def update(self, dt: float) -> None:
        for p in self.particles:
            p.life -= dt
            p.vy += 220.0 * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.particles = [p for p in self.particles if p.life > 0.0]

        for i in self.impacts:
            i.life -= dt
            i.radius += 200.0 * dt
        self.impacts = [i for i in self.impacts if i.life > 0.0]

        self.shake_amount *= 0.84
        if self.shake_amount < 0.01:
            self.shake_amount = 0.0

    def shake_offset(self) -> tuple[int, int]:
        if self.shake_amount <= 0.0:
            return 0, 0
        return int(uniform(-self.shake_amount, self.shake_amount)), int(
            uniform(-self.shake_amount, self.shake_amount)
        )

    def draw(self, frame: cv2.typing.MatLike) -> None:
        overlay = frame.copy()
        for p in self.particles:
            alpha = min(1.0, p.life * 2.0)
            c = tuple(int(ch * alpha) for ch in p.color)
            cv2.circle(overlay, (int(p.x), int(p.y)), p.size, c, -1, cv2.LINE_AA)

        for i in self.impacts:
            alpha = min(1.0, i.life * 4.0)
            color = tuple(int(ch * alpha) for ch in i.color)
            cv2.circle(overlay, (int(i.x), int(i.y)), int(i.radius), color, 2, cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)


def draw_glow_circle(
    frame: cv2.typing.MatLike,
    center: tuple[float, float],
    radius: int,
    color: tuple[int, int, int],
    glow_strength: float = 1.0,
    thickness: int = -1,
) -> None:
    x, y = int(center[0]), int(center[1])
    overlay = frame.copy()
    for step in range(4, 0, -1):
        blur_r = int(radius + step * (6 + glow_strength * 5))
        alpha = 0.045 * step * glow_strength
        cv2.circle(overlay, (x, y), blur_r, color, thickness, cv2.LINE_AA)
        cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, frame)
    cv2.circle(frame, (x, y), radius, color, thickness, cv2.LINE_AA)


def draw_energy_trail(
    frame: cv2.typing.MatLike,
    points: Iterable[tuple[float, float]],
    color: tuple[int, int, int],
) -> None:
    pts = [(int(p[0]), int(p[1])) for p in points]
    if len(pts) < 2:
        return
    for i in range(1, len(pts)):
        thickness = max(1, int(6 * (i / len(pts))))
        cv2.line(frame, pts[i - 1], pts[i], color, thickness, cv2.LINE_AA)


def draw_hand_debug(frame: cv2.typing.MatLike, hands: list[HandData]) -> None:
    for hand in hands:
        x, y, w, h = hand.bbox
        cv2.rectangle(frame, (x, y), (x + w, y + h), (100, 220, 255), 1, cv2.LINE_AA)
        cv2.circle(frame, (int(hand.palm_center[0]), int(hand.palm_center[1])), 4, (80, 255, 220), -1)
        for _, (lx, ly, _) in hand.landmarks_px.items():
            cv2.circle(frame, (int(lx), int(ly)), 2, (210, 255, 180), -1, cv2.LINE_AA)
        cv2.putText(
            frame,
            f"{hand.handedness} {hand.confidence:.2f}",
            (x, max(18, y - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )


def draw_enemy_projectile(frame: cv2.typing.MatLike, projectile: dict) -> None:
    pos = projectile["pos"]
    radius = int(projectile["radius"])
    draw_glow_circle(frame, (pos[0], pos[1]), radius, config.COLOR_RED, glow_strength=0.7)


def add_vignette(frame: cv2.typing.MatLike, strength: float = 0.35) -> None:
    h, w = frame.shape[:2]
    y = np.linspace(-1.0, 1.0, h)
    x = np.linspace(-1.0, 1.0, w)
    xx, yy = np.meshgrid(x, y)
    dist = np.sqrt(xx * xx + yy * yy)
    mask = np.clip(1.0 - dist * strength, 0.35, 1.0)
    frame[:] = (frame.astype(np.float32) * mask[..., None]).astype(np.uint8)
