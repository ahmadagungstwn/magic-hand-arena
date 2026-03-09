from __future__ import annotations

import cv2

import config
from core.game_state import GameState


def _title(frame: cv2.typing.MatLike, text: str, y: int, scale: float = 1.1) -> None:
    h, w = frame.shape[:2]
    size, _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_DUPLEX, scale, 2)
    x = (w - size[0]) // 2
    cv2.putText(frame, text, (x + 2, y + 2), cv2.FONT_HERSHEY_DUPLEX, scale, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_DUPLEX, scale, config.COLOR_CYAN, 2, cv2.LINE_AA)


def draw_splash(frame: cv2.typing.MatLike) -> None:
    h, _ = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (15, 12, 22), -1)
    cv2.addWeighted(overlay, 0.42, frame, 0.58, 0, frame)
    _title(frame, "MAGIC HAND ARENA", h // 2 - 15, 1.2)
    _title(frame, "Initializing Camera + Hand Tracking...", h // 2 + 35, 0.55)


def draw_start_menu(frame: cv2.typing.MatLike, state: GameState) -> None:
    h, _ = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (12, 8, 18), -1)
    cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
    _title(frame, "MAGIC HAND ARENA", h // 2 - 85, 1.2)
    _title(frame, "S : Start Game", h // 2 - 15, 0.72)
    _title(frame, "Pinch gesture also starts", h // 2 + 20, 0.56)
    _title(frame, "P : Pause | Q : Quit", h // 2 + 52, 0.5)
    _title(frame, f"High Score: {state.high_score}", h // 2 + 95, 0.68)


def draw_pause(frame: cv2.typing.MatLike) -> None:
    h, _ = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (8, 8, 8), -1)
    cv2.addWeighted(overlay, 0.45, frame, 0.55, 0, frame)
    _title(frame, "PAUSED", h // 2 - 10, 1.2)
    _title(frame, "Press P to Resume", h // 2 + 45, 0.62)


def draw_game_over(frame: cv2.typing.MatLike, state: GameState) -> None:
    h, _ = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (20, 14, 14), -1)
    cv2.addWeighted(overlay, 0.52, frame, 0.48, 0, frame)
    _title(frame, "GAME OVER", h // 2 - 80, 1.15)
    _title(frame, f"Score: {state.score}", h // 2 - 18, 0.78)
    _title(frame, f"Best Combo: x{state.best_combo}", h // 2 + 20, 0.64)
    _title(frame, f"Accuracy: {state.accuracy:0.1f}%", h // 2 + 54, 0.64)
    _title(frame, "R : Restart | Q : Quit", h // 2 + 94, 0.56)
