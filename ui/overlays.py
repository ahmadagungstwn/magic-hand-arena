from __future__ import annotations

import cv2

import config


def draw_tutorial(frame: cv2.typing.MatLike, remaining: float) -> None:
    if remaining <= 0:
        return
    alpha = max(0.25, min(0.8, remaining / config.TUTORIAL_DURATION))
    overlay = frame.copy()
    cv2.rectangle(overlay, (18, 104), (500, 245), (16, 16, 24), -1)
    cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, frame)

    lines = [
        "Gesture Tutorial",
        "Open Palm: Aim orb",
        "Fist: Charge power",
        "Fist -> Open + Flick: Throw",
        "Swipe Left/Right: Area slash",
        "Two Open Hands: Shield",
    ]
    for i, line in enumerate(lines):
        scale = 0.65 if i == 0 else 0.52
        color = config.COLOR_CYAN if i == 0 else config.COLOR_WHITE
        cv2.putText(
            frame,
            line,
            (32, 128 + i * 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            color,
            2 if i == 0 else 1,
            cv2.LINE_AA,
        )


def draw_target_hint(frame: cv2.typing.MatLike, text: str) -> None:
    if not text:
        return
    h, w = frame.shape[:2]
    cv2.putText(
        frame,
        text,
        (w // 2 - 130, h - 56),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        config.COLOR_GOLD,
        2,
        cv2.LINE_AA,
    )
