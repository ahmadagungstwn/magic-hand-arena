from __future__ import annotations

from dataclasses import dataclass

import config


@dataclass
class Shield:
    x: float
    y: float
    active: bool = False
    duration_left: float = 0.0
    cooldown_left: float = 0.0
    radius: float = float(config.SHIELD_RADIUS)
    pulse: float = 0.0

    def update(self, dt: float, center: tuple[float, float]) -> None:
        self.x, self.y = center
        self.pulse += dt * 6.0
        if self.active:
            self.duration_left -= dt
            if self.duration_left <= 0.0:
                self.active = False
                self.duration_left = 0.0
                self.cooldown_left = config.SHIELD_COOLDOWN_SECONDS
        elif self.cooldown_left > 0.0:
            self.cooldown_left = max(0.0, self.cooldown_left - dt)

    def activate(self) -> bool:
        if self.active or self.cooldown_left > 0.0:
            return False
        self.active = True
        self.duration_left = config.SHIELD_DURATION_SECONDS
        return True

    @property
    def is_ready(self) -> bool:
        return (not self.active) and self.cooldown_left <= 0.0
