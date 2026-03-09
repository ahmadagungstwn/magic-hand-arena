from __future__ import annotations

from dataclasses import dataclass
from random import choice, random, uniform

import config
from core.utils import clamp


@dataclass
class Target:
    type_name: str
    x: float
    y: float
    radius: float
    health: float
    speed: float
    reward: int
    alive: bool = True
    is_decoy: bool = False
    hit_flash: float = 0.0
    dir_x: float = 1.0
    dir_y: float = 0.0
    phase: float = 0.0
    fire_timer: float = 0.0

    @property
    def pos(self) -> tuple[float, float]:
        return self.x, self.y

    def update(self, dt: float, width: int, height: int) -> None:
        self.phase += dt
        if self.type_name == "basic":
            self.x += self.dir_x * self.speed * dt
            self.y += self.dir_y * self.speed * dt * 0.6
        elif self.type_name == "fast":
            self.x += self.dir_x * self.speed * dt * 1.4
            self.y += self.dir_y * self.speed * dt * 0.7
        elif self.type_name == "armored":
            self.x += self.dir_x * self.speed * dt * 0.65
            self.y += self.dir_y * self.speed * dt * 0.35
        elif self.type_name == "decoy":
            self.x += self.dir_x * self.speed * dt * 1.1
            self.y += (self.dir_y * self.speed * dt) + (22.0 * dt * uniform(-1, 1))
        elif self.type_name == "boss":
            self.x += self.dir_x * self.speed * dt * 0.9
            self.y += (self.speed * 0.4 * dt) * uniform(-1, 1)

        if self.x < self.radius:
            self.x = self.radius
            self.dir_x *= -1
        if self.x > width - self.radius:
            self.x = width - self.radius
            self.dir_x *= -1
        if self.y < self.radius + 70:
            self.y = self.radius + 70
            self.dir_y *= -1
        if self.y > height - self.radius - 20:
            self.y = height - self.radius - 20
            self.dir_y *= -1

        self.hit_flash = max(0.0, self.hit_flash - dt * 4.0)
        self.fire_timer -= dt

    def apply_damage(self, damage: float) -> bool:
        if not self.alive:
            return False
        self.health -= damage
        self.hit_flash = 1.0
        if self.health <= 0.0:
            self.alive = False
            return True
        return False

    def can_fire(self) -> bool:
        if not self.alive:
            return False
        if self.type_name not in {"armored", "boss"}:
            return False
        return self.fire_timer <= 0.0

    def reset_fire_timer(self) -> None:
        base = config.ENEMY_SHOT_INTERVAL
        if self.type_name == "boss":
            base *= 0.65
        self.fire_timer = uniform(base * 0.65, base * 1.2)

    @staticmethod
    def spawn(wave: int, width: int, height: int) -> "Target":
        weights = [("basic", 55), ("fast", 20), ("armored", 15), ("decoy", 8), ("boss", 2)]
        if wave <= 2:
            weights = [("basic", 75), ("fast", 18), ("armored", 7)]
        elif wave <= 4:
            weights = [("basic", 55), ("fast", 25), ("armored", 15), ("decoy", 5)]
        roll = uniform(0, sum(w for _, w in weights))
        picked = "basic"
        cursor = 0.0
        for name, weight in weights:
            cursor += weight
            if roll <= cursor:
                picked = name
                break

        base_speed = config.BASE_TARGET_SPEED + (wave - 1) * config.TARGET_SPEED_PER_WAVE
        radius = clamp(
            config.BASE_TARGET_RADIUS - wave * 2.0 + uniform(-4, 4),
            config.MIN_TARGET_RADIUS,
            config.BASE_TARGET_RADIUS + 12,
        )
        hp = 1.0
        reward = config.SCORE_HIT
        speed_mult = 1.0
        decoy = False
        if picked == "fast":
            speed_mult = 1.55
            reward = config.SCORE_FAST_HIT
            radius *= 0.82
        elif picked == "armored":
            hp = 2.8
            speed_mult = 0.75
            reward = 18
            radius *= 1.15
        elif picked == "decoy":
            hp = 1.0
            speed_mult = 1.25
            reward = 0
            decoy = True
            radius *= 0.9
        elif picked == "boss":
            hp = 6.0 + wave * 0.5
            speed_mult = 0.95
            reward = 120
            radius *= 1.6

        side = choice(["left", "right"])
        x = radius + 8 if side == "left" else width - radius - 8
        y = uniform(radius + 90, height - radius - 25)
        dir_x = 1.0 if side == "left" else -1.0
        dir_y = uniform(-0.6, 0.6)

        target = Target(
            type_name=picked,
            x=x,
            y=y,
            radius=radius,
            health=hp,
            speed=base_speed * speed_mult,
            reward=reward,
            is_decoy=decoy,
            dir_x=dir_x,
            dir_y=dir_y,
        )
        target.reset_fire_timer()
        return target
