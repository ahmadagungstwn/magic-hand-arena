from __future__ import annotations

from dataclasses import dataclass
from random import uniform

import config
from core.utils import clamp
from gameplay.target import Target


@dataclass
class EnemyBolt:
    x: float
    y: float
    vx: float
    vy: float
    radius: float = 8.0
    alive: bool = True

    @property
    def pos(self) -> tuple[float, float]:
        return self.x, self.y

    def update(self, dt: float, width: int, height: int) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < -30 or self.x > width + 30 or self.y < -30 or self.y > height + 30:
            self.alive = False


class WaveManager:
    def __init__(self) -> None:
        self.current_wave = 1
        self.targets: list[Target] = []
        self.enemy_bolts: list[EnemyBolt] = []
        self.spawn_timer = 0.0
        self.spawned = 0
        self.destroyed = 0
        self.misses_in_wave = 0
        self.quota = config.WAVE_BASE_QUOTA

    def start_wave(self, wave: int) -> None:
        self.current_wave = wave
        self.targets.clear()
        self.enemy_bolts.clear()
        self.spawn_timer = 0.0
        self.spawned = 0
        self.destroyed = 0
        self.misses_in_wave = 0
        self.quota = config.WAVE_BASE_QUOTA + max(0, wave - 1) * config.WAVE_QUOTA_SCALE

    @property
    def spawn_interval(self) -> float:
        return clamp(
            config.BASE_SPAWN_INTERVAL - (self.current_wave - 1) * 0.08,
            config.MIN_SPAWN_INTERVAL,
            config.BASE_SPAWN_INTERVAL,
        )

    @property
    def max_targets(self) -> int:
        return int(
            clamp(
                config.BASE_MAX_TARGETS + (self.current_wave - 1) * 0.6,
                config.BASE_MAX_TARGETS,
                config.MAX_TARGETS_CAP,
            )
        )

    def update(self, dt: float, width: int, height: int, player_center: tuple[float, float]) -> None:
        self.spawn_timer -= dt
        if (
            self.spawned < self.quota
            and len([t for t in self.targets if t.alive]) < self.max_targets
            and self.spawn_timer <= 0.0
        ):
            self.targets.append(Target.spawn(self.current_wave, width, height))
            self.spawned += 1
            self.spawn_timer = self.spawn_interval + uniform(-0.12, 0.12)

        for target in self.targets:
            if not target.alive:
                continue
            target.update(dt, width, height)
            if target.can_fire():
                dx = player_center[0] - target.x
                dy = player_center[1] - target.y
                mag = max(1e-4, (dx * dx + dy * dy) ** 0.5)
                speed = 250.0 + self.current_wave * 25.0
                self.enemy_bolts.append(
                    EnemyBolt(x=target.x, y=target.y, vx=dx / mag * speed, vy=dy / mag * speed)
                )
                target.reset_fire_timer()

        for bolt in self.enemy_bolts:
            if bolt.alive:
                bolt.update(dt, width, height)

        self.targets = [t for t in self.targets if t.alive]
        self.enemy_bolts = [b for b in self.enemy_bolts if b.alive]

    def register_destroyed_target(self) -> None:
        self.destroyed += 1

    def register_miss(self) -> None:
        self.misses_in_wave += 1

    def is_wave_complete(self) -> bool:
        alive_count = len([t for t in self.targets if t.alive])
        return self.spawned >= self.quota and alive_count == 0

    def perfect_wave(self) -> bool:
        return self.misses_in_wave <= 0

    def apply_swipe_attack(self, player_pos: tuple[float, float], direction: str) -> list[Target]:
        hit_targets: list[Target] = []
        px, py = player_pos
        for target in self.targets:
            if not target.alive:
                continue
            dx = target.x - px
            dy = abs(target.y - py)
            if dy > 220:
                continue
            if direction == "swipe_left" and dx > 0:
                continue
            if direction == "swipe_right" and dx < 0:
                continue
            if abs(dx) < 320:
                target.alive = False
                hit_targets.append(target)
        return hit_targets
