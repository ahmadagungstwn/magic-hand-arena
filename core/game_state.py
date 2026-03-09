from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List

import config


class GameMode(str, Enum):
    SPLASH = "splash"
    START_MENU = "start_menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"


@dataclass
class FloatingMessage:
    text: str
    ttl: float
    color: tuple[int, int, int]


@dataclass
class GameState:
    mode: GameMode = GameMode.SPLASH
    score: int = 0
    health: int = config.STARTING_HEALTH
    combo: int = 0
    best_combo: int = 0
    shots: int = 0
    hits: int = 0
    misses: int = 0
    wave: int = 1
    timer: float = config.ROUND_TIME_SECONDS
    high_score: int = 0
    tutorial_until: float = 0.0
    last_hit_time: float = 0.0
    messages: List[FloatingMessage] = field(default_factory=list)
    _storage_file: Path = field(default_factory=lambda: config.HIGH_SCORE_FILE)

    def load_high_score(self) -> None:
        if not self._storage_file.exists():
            self.high_score = 0
            return
        try:
            payload = json.loads(self._storage_file.read_text(encoding="utf-8"))
            self.high_score = int(payload.get("high_score", 0))
        except Exception:
            self.high_score = 0

    def save_high_score(self) -> None:
        payload = {"high_score": int(self.high_score)}
        self._storage_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def start_run(self, now: float) -> None:
        self.mode = GameMode.PLAYING
        self.score = 0
        self.health = config.STARTING_HEALTH
        self.combo = 0
        self.best_combo = 0
        self.shots = 0
        self.hits = 0
        self.misses = 0
        self.wave = 1
        self.timer = config.ROUND_TIME_SECONDS
        self.tutorial_until = now + config.TUTORIAL_DURATION
        self.last_hit_time = now
        self.messages.clear()

    def set_game_over(self) -> None:
        self.mode = GameMode.GAME_OVER
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_high_score()

    def toggle_pause(self) -> None:
        if self.mode == GameMode.PLAYING:
            self.mode = GameMode.PAUSED
        elif self.mode == GameMode.PAUSED:
            self.mode = GameMode.PLAYING

    def update_playing(self, dt: float, now: float) -> None:
        if self.mode != GameMode.PLAYING:
            return
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 0
            self.set_game_over()
            return
        if self.health <= 0:
            self.health = 0
            self.set_game_over()
            return
        if self.combo > 0 and (now - self.last_hit_time) > config.COMBO_TIMEOUT_SECONDS:
            self.combo = 0
        self._update_messages(dt)

    def register_shot(self) -> None:
        self.shots += 1

    def register_hit(self, points: int, now: float, fast: bool = False) -> None:
        self.hits += 1
        self.score += max(0, points)
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)
        self.last_hit_time = now
        if fast:
            self.score += config.SCORE_FAST_HIT - config.SCORE_HIT
        self.messages.append(FloatingMessage(text=f"HIT +{points}", ttl=0.7, color=config.COLOR_GOLD))
        if self.combo > 0 and self.combo % 5 == 0:
            self.score += config.SCORE_COMBO_BONUS
            self.messages.append(
                FloatingMessage(
                    text=f"COMBO x{self.combo} +{config.SCORE_COMBO_BONUS}",
                    ttl=1.0,
                    color=config.COLOR_PURPLE,
                )
            )

    def register_miss(self) -> None:
        self.misses += 1
        self.combo = 0
        self.health = max(0, self.health - config.MISS_HEALTH_PENALTY)
        self.messages.append(FloatingMessage(text="MISS", ttl=0.55, color=config.COLOR_RED))

    def register_decoy_hit(self) -> None:
        self.health = max(0, self.health - config.DECOY_HEALTH_PENALTY)
        self.combo = 0
        self.messages.append(
            FloatingMessage(
                text=f"DECOY -{config.DECOY_HEALTH_PENALTY} HP",
                ttl=0.8,
                color=config.COLOR_RED,
            )
        )

    def on_wave_clear(self, perfect: bool) -> None:
        self.wave += 1
        if perfect:
            self.score += config.PERFECT_WAVE_BONUS
            self.messages.append(
                FloatingMessage(
                    text=f"PERFECT WAVE +{config.PERFECT_WAVE_BONUS}",
                    ttl=1.2,
                    color=config.COLOR_CYAN,
                )
            )

    @property
    def accuracy(self) -> float:
        if self.shots <= 0:
            return 0.0
        return (self.hits / self.shots) * 100.0

    def _update_messages(self, dt: float) -> None:
        next_messages: List[FloatingMessage] = []
        for msg in self.messages:
            msg.ttl -= dt
            if msg.ttl > 0:
                next_messages.append(msg)
        self.messages = next_messages
