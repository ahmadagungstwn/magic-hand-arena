from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Tuple

import numpy as np

import config
from core.utils import clamp, normalize


@dataclass
class Projectile:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    power: float
    life: float = config.PROJECTILE_LIFETIME
    alive: bool = True
    trail: Deque[Tuple[float, float]] = field(default_factory=lambda: deque(maxlen=12))
    speed: float = 0.0

    def update(self, dt: float, width: int, height: int) -> bool:
        if not self.alive:
            return False
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.trail.append((self.x, self.y))
        if (
            self.life <= 0.0
            or self.x < -40
            or self.x > width + 40
            or self.y < -40
            or self.y > height + 40
        ):
            self.alive = False
            return True
        return False


@dataclass
class MagicOrb:
    x: float
    y: float
    charge: float = 0.0
    angle: float = 0.0
    state: str = "idle"
    projectiles: list[Projectile] = field(default_factory=list)
    _expired_since_last_frame: int = 0

    def update_anchor(self, anchor: tuple[float, float], dt: float, gesture: str) -> None:
        ax, ay = anchor
        self.angle += dt * 4.0
        orbit_r = 20.0 + 30.0 * self.charge
        self.x = ax + np.cos(self.angle) * orbit_r
        self.y = ay + np.sin(self.angle) * orbit_r

        if gesture == "fist":
            self.state = "charging"
            self.charge = clamp(self.charge + config.CHARGE_RATE * dt, 0.0, 1.0)
        else:
            if self.charge > 0.2:
                self.state = "ready"
            else:
                self.state = "idle"
            self.charge = clamp(self.charge - config.CHARGE_DECAY_RATE * dt, 0.0, 1.0)

    def throw(self, direction: tuple[float, float]) -> Projectile | None:
        if self.charge < 0.16:
            return None
        if len(self.projectiles) >= config.MAX_PROJECTILES:
            return None
        vec = normalize(np.asarray(direction, dtype=np.float32))
        if np.linalg.norm(vec) <= 1e-6:
            vec = np.array([0.0, -1.0], dtype=np.float32)
        speed = config.PROJECTILE_BASE_SPEED * (0.65 + 0.85 * self.charge)
        radius = 8.0 + 10.0 * self.charge
        power = 1.0 + 2.1 * self.charge
        proj = Projectile(
            x=self.x,
            y=self.y,
            vx=float(vec[0] * speed),
            vy=float(vec[1] * speed),
            radius=radius,
            power=power,
            speed=speed,
        )
        self.projectiles.append(proj)
        self.charge = 0.0
        self.state = "thrown"
        return proj

    def update_projectiles(self, dt: float, width: int, height: int) -> None:
        self._expired_since_last_frame = 0
        for proj in self.projectiles:
            expired = proj.update(dt, width, height)
            if expired:
                self._expired_since_last_frame += 1
        self.projectiles = [p for p in self.projectiles if p.alive]

    def consume_expired_count(self) -> int:
        count = self._expired_since_last_frame
        self._expired_since_last_frame = 0
        return count
