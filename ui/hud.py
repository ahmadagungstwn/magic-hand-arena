from __future__ import annotations

import cv2

import config
from core.game_state import GameState


def _draw_text(
    frame: cv2.typing.MatLike,
    text: str,
    pos: tuple[int, int],
    scale: float,
    color: tuple[int, int, int],
    thickness: int = 2,
) -> None:
    cv2.putText(frame, text, (pos[0] + 1, pos[1] + 1), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 1)
    cv2.putText(frame, text, pos, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def draw_hud(
    frame: cv2.typing.MatLike,
    state: GameState,
    gesture_label: str,
    charge: float,
    shield_active: bool,
    shield_cooldown: float,
    fps: float,
) -> None:
    h, w = frame.shape[:2]
    panel = frame.copy()
    cv2.rectangle(panel, (12, 8), (w - 12, 94), (30, 25, 20), -1)
    cv2.addWeighted(panel, 0.35, frame, 0.65, 0, frame)

    _draw_text(frame, f"Score: {state.score}", (22, 36), 0.8, config.COLOR_GOLD, 2)
    _draw_text(frame, f"Time: {state.timer:05.1f}", (w - 225, 36), 0.8, config.COLOR_CYAN, 2)
    _draw_text(frame, f"Wave: {state.wave}", (22, 66), 0.62, config.COLOR_WHITE, 2)
    _draw_text(frame, f"Combo x{state.combo}", (w // 2 - 70, 42), 0.76, config.COLOR_PURPLE, 2)
    _draw_text(frame, f"Gesture: {gesture_label}", (w // 2 - 110, 70), 0.56, config.COLOR_WHITE, 2)
    _draw_text(frame, f"FPS: {fps:04.1f}", (w - 128, 70), 0.54, config.COLOR_WHITE, 1)

    bar_x, bar_y = 24, h - 30
    bar_w, bar_h = 240, 16
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (50, 50, 50), -1)
    hp_w = int((state.health / max(1, config.STARTING_HEALTH)) * bar_w)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + hp_w, bar_y + bar_h), (70, 220, 90), -1)
    _draw_text(frame, "Health", (bar_x, bar_y - 5), 0.45, config.COLOR_WHITE, 1)

    charge_x = 295
    charge_w = 220
    cv2.rectangle(frame, (charge_x, bar_y), (charge_x + charge_w, bar_y + bar_h), (50, 50, 50), -1)
    fill_w = int(max(0.0, min(1.0, charge)) * charge_w)
    cv2.rectangle(frame, (charge_x, bar_y), (charge_x + fill_w, bar_y + bar_h), (255, 170, 80), -1)
    _draw_text(frame, "Charge", (charge_x, bar_y - 5), 0.45, config.COLOR_WHITE, 1)

    shield_txt = "SHIELD ACTIVE" if shield_active else f"Shield CD: {shield_cooldown:0.1f}s"
    shield_col = config.COLOR_CYAN if shield_active else config.COLOR_WHITE
    _draw_text(frame, shield_txt, (w - 240, bar_y - 5), 0.45, shield_col, 1)

    for i, msg in enumerate(state.messages[-4:]):
        alpha = max(0.25, min(1.0, msg.ttl))
        col = tuple(int(c * alpha) for c in msg.color)
        _draw_text(frame, msg.text, (w // 2 - 110, 110 + i * 22), 0.58, col, 2)
