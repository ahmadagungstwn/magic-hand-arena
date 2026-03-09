from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from math import hypot
from typing import Deque, Dict, List, Tuple

import numpy as np

import config
from core.tracker import HandData


GestureName = str


@dataclass
class GestureEvent:
    name: GestureName
    handedness: str
    phase: str
    confidence: float
    velocity: Tuple[float, float]


@dataclass
class GestureInfo:
    current_gesture: GestureName
    confidence: float
    velocity: Tuple[float, float]


@dataclass
class _HandHistory:
    candidates: Deque[GestureName] = field(
        default_factory=lambda: deque(maxlen=config.GESTURE_BUFFER_SIZE)
    )
    positions: Deque[Tuple[float, float, float]] = field(default_factory=lambda: deque(maxlen=8))
    areas: Deque[float] = field(default_factory=lambda: deque(maxlen=8))
    current: GestureName = "none"
    current_confidence: float = 0.0
    last_swipe_time: float = -999.0
    last_throw_time: float = -999.0


class GestureRecognizer:
    def __init__(self, frame_size: Tuple[int, int]) -> None:
        self.frame_width, self.frame_height = frame_size
        self._state: Dict[str, _HandHistory] = {}
        self._shield_active = False
        self._last_shield_toggle = -999.0

    def _count_open_fingers(self, hand: HandData) -> tuple[int, float]:
        palm = hand.palm_center
        lm = hand.landmarks_px
        finger_pairs = [(8, 6), (12, 10), (16, 14), (20, 18)]
        open_flags = []
        ratios = []
        for tip_idx, pip_idx in finger_pairs:
            tip = lm[tip_idx]
            pip = lm[pip_idx]
            tip_d = hypot(tip[0] - palm[0], tip[1] - palm[1])
            pip_d = hypot(pip[0] - palm[0], pip[1] - palm[1])
            ratio = tip_d / max(1e-5, pip_d)
            ratios.append(ratio)
            open_flags.append(ratio > config.OPEN_FINGER_RATIO)
        return sum(open_flags), float(np.mean(ratios))

    def _classify(self, hand: HandData) -> tuple[GestureName, float]:
        lm = hand.landmarks_px
        bbox = hand.bbox
        hand_scale = max(20.0, hypot(bbox[2], bbox[3]))

        thumb_tip = lm[4]
        index_tip = lm[8]
        pinch_distance = hypot(thumb_tip[0] - index_tip[0], thumb_tip[1] - index_tip[1])
        pinch_ratio = pinch_distance / hand_scale
        if pinch_ratio < config.PINCH_RATIO:
            conf = 1.0 - min(1.0, pinch_ratio / config.PINCH_RATIO)
            return "pinch", float(conf)

        open_count, openness = self._count_open_fingers(hand)
        if open_count >= 4:
            conf = min(1.0, 0.65 + (openness - config.OPEN_FINGER_RATIO))
            return "open_palm", float(conf)
        if open_count <= 1:
            conf = min(1.0, 0.7 + (config.OPEN_FINGER_RATIO - openness))
            return "fist", float(conf)
        return "none", 0.45

    def _velocity(self, history: _HandHistory) -> Tuple[float, float]:
        if len(history.positions) < 2:
            return 0.0, 0.0
        items = list(history.positions)
        diffs = []
        for i in range(1, len(items)):
            x0, y0, t0 = items[i - 1]
            x1, y1, t1 = items[i]
            dt = max(1e-4, t1 - t0)
            diffs.append(((x1 - x0) / dt, (y1 - y0) / dt))
        if not diffs:
            return 0.0, 0.0
        arr = np.asarray(diffs[-3:], dtype=np.float32)
        avg = arr.mean(axis=0)
        return float(avg[0]), float(avg[1])

    def update(
        self, hands: List[HandData], dt: float, now: float
    ) -> tuple[Dict[str, GestureInfo], List[GestureEvent], bool]:
        del dt
        events: List[GestureEvent] = []
        info: Dict[str, GestureInfo] = {}
        seen_keys = set()

        for hand in hands:
            key = hand.handedness
            seen_keys.add(key)
            history = self._state.setdefault(key, _HandHistory())
            history.positions.append((hand.centroid[0], hand.centroid[1], now))
            history.areas.append(hand.area_ratio)

            candidate, conf = self._classify(hand)
            history.candidates.append(candidate)
            vote = Counter(history.candidates).most_common(1)[0]
            stable = vote[0] if vote[1] >= config.GESTURE_CONFIRM_COUNT else history.current

            prev = history.current
            velocity = self._velocity(history)
            speed = hypot(velocity[0], velocity[1])

            if stable != prev:
                if prev != "none":
                    events.append(
                        GestureEvent(
                            name=prev,
                            handedness=key,
                            phase="released",
                            confidence=history.current_confidence,
                            velocity=velocity,
                        )
                    )
                if stable != "none":
                    events.append(
                        GestureEvent(
                            name=stable,
                            handedness=key,
                            phase="start",
                            confidence=conf,
                            velocity=velocity,
                        )
                    )
                history.current = stable
                history.current_confidence = conf
            elif history.current != "none":
                events.append(
                    GestureEvent(
                        name=history.current,
                        handedness=key,
                        phase="hold",
                        confidence=history.current_confidence,
                        velocity=velocity,
                    )
                )

            vx, vy = velocity
            if (
                abs(vx) > config.SWIPE_VELOCITY_THRESHOLD
                and abs(vx) > abs(vy) * 1.2
                and now - history.last_swipe_time > config.SWIPE_DEBOUNCE_SECONDS
            ):
                swipe_name = "swipe_right" if vx > 0 else "swipe_left"
                history.last_swipe_time = now
                events.append(
                    GestureEvent(
                        name=swipe_name,
                        handedness=key,
                        phase="start",
                        confidence=0.9,
                        velocity=velocity,
                    )
                )

            if (
                prev == "fist"
                and history.current == "open_palm"
                and speed > config.THROW_VELOCITY_THRESHOLD
                and now - history.last_throw_time > config.THROW_COOLDOWN_SECONDS
            ):
                history.last_throw_time = now
                events.append(
                    GestureEvent(
                        name="throw",
                        handedness=key,
                        phase="start",
                        confidence=min(1.0, speed / (config.THROW_VELOCITY_THRESHOLD * 1.4)),
                        velocity=velocity,
                    )
                )

            info[key] = GestureInfo(
                current_gesture=history.current,
                confidence=history.current_confidence,
                velocity=velocity,
            )

        for key in list(self._state.keys()):
            if key not in seen_keys:
                stale = self._state[key]
                if stale.current != "none":
                    events.append(
                        GestureEvent(
                            name=stale.current,
                            handedness=key,
                            phase="released",
                            confidence=stale.current_confidence,
                            velocity=(0.0, 0.0),
                        )
                    )
                stale.current = "none"
                stale.candidates.clear()
                stale.positions.clear()
                stale.areas.clear()

        shield_condition = False
        if len(hands) >= 2:
            left = next((h for h in hands if h.handedness.lower() == "left"), hands[0])
            right = next((h for h in hands if h.handedness.lower() == "right"), hands[1])
            left_g = info.get(left.handedness)
            right_g = info.get(right.handedness)
            if left_g and right_g:
                hands_open = (
                    left_g.current_gesture == "open_palm" and right_g.current_gesture == "open_palm"
                )
                dist = hypot(
                    left.palm_center[0] - right.palm_center[0],
                    left.palm_center[1] - right.palm_center[1],
                )
                ratio = dist / max(1.0, self.frame_width)
                shield_condition = (
                    hands_open
                    and config.SHIELD_MIN_DISTANCE_RATIO <= ratio <= config.SHIELD_MAX_DISTANCE_RATIO
                )

        if shield_condition and not self._shield_active:
            if now - self._last_shield_toggle > config.SHIELD_DEBOUNCE_SECONDS:
                self._shield_active = True
                self._last_shield_toggle = now
                events.append(
                    GestureEvent(
                        name="two_hand_shield",
                        handedness="both",
                        phase="start",
                        confidence=0.95,
                        velocity=(0.0, 0.0),
                    )
                )
        elif not shield_condition and self._shield_active:
            self._shield_active = False
            self._last_shield_toggle = now
            events.append(
                GestureEvent(
                    name="two_hand_shield",
                    handedness="both",
                    phase="released",
                    confidence=0.8,
                    velocity=(0.0, 0.0),
                )
            )

        return info, events, self._shield_active
