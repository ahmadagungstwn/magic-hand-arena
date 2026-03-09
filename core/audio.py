from __future__ import annotations

from pathlib import Path

import config


class AudioManager:
    def __init__(self) -> None:
        self.enabled = False
        self._sounds: dict[str, object] = {}
        self._mixer = None
        self._try_init()

    def _try_init(self) -> None:
        try:
            import pygame

            pygame.mixer.init()
            self._mixer = pygame.mixer
            self.enabled = True
            self._load_default_assets()
        except Exception:
            self.enabled = False

    def _load_default_assets(self) -> None:
        if not self.enabled:
            return
        mapping = {
            "spawn": "spawn.wav",
            "charge": "charge.wav",
            "throw": "throw.wav",
            "hit": "hit.wav",
            "shield": "shield.wav",
            "combo": "combo.wav",
            "game_over": "game_over.wav",
        }
        for key, filename in mapping.items():
            path = Path(config.SOUNDS_DIR) / filename
            if path.exists():
                try:
                    self._sounds[key] = self._mixer.Sound(str(path))
                except Exception:
                    continue

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        sound = self._sounds.get(name)
        if sound is None:
            return
        try:
            sound.play()
        except Exception:
            return
