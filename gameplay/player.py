from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from core.gestures import GestureEvent, GestureInfo
from core.tracker import HandData
from core.utils import EMA2D
from gameplay.orb import MagicOrb, Projectile
from gameplay.shield import Shield


@dataclass
class PlayerUpdateResult:
    gesture_label: str
    projectile: Optional[Projectile]
    swipe_direction: Optional[str]
    shield_activated: bool
    pinch_active: bool


class PlayerController:
    def __init__(self, width: int, height: int) -> None:
        self.aim = (width * 0.5, height * 0.72)
        self.smoother = EMA2D(alpha=0.38)
        self.orb = MagicOrb(x=self.aim[0], y=self.aim[1])
        self.shield = Shield(x=self.aim[0], y=self.aim[1])
        self.primary_handedness = "Right"
        self.last_velocity = (0.0, -1.0)

    def reset(self, width: int, height: int) -> None:
        self.aim = (width * 0.5, height * 0.72)
        self.smoother = EMA2D(alpha=0.38)
        self.orb = MagicOrb(x=self.aim[0], y=self.aim[1])
        self.shield = Shield(x=self.aim[0], y=self.aim[1])
        self.primary_handedness = "Right"
        self.last_velocity = (0.0, -1.0)

    def _pick_control_hand(self, hands: List[HandData]) -> HandData | None:
        if not hands:
            return None
        preferred = next((h for h in hands if h.handedness == self.primary_handedness), None)
        if preferred is not None:
            return preferred
        preferred = next((h for h in hands if h.handedness == "Right"), None)
        if preferred is not None:
            self.primary_handedness = "Right"
            return preferred
        self.primary_handedness = hands[0].handedness
        return hands[0]

    def update(
        self,
        hands: List[HandData],
        gesture_info: dict[str, GestureInfo],
        events: List[GestureEvent],
        dt: float,
        width: int,
        height: int,
        allow_actions: bool = True,
    ) -> PlayerUpdateResult:
        hand = self._pick_control_hand(hands)
        gesture_label = "NO HAND"
        projectile: Projectile | None = None
        swipe_direction: str | None = None
        shield_activated = False
        pinch_active = False

        if hand is not None:
            self.aim = self.smoother.update(hand.palm_center)
            info = gesture_info.get(hand.handedness)
            current_gesture = info.current_gesture if info else "none"
            gesture_label = current_gesture.upper()
            pinch_active = current_gesture == "pinch"
            if info is not None:
                self.last_velocity = info.velocity
            self.orb.update_anchor(self.aim, dt, current_gesture)
        else:
            self.orb.update_anchor(self.aim, dt, "none")

        for event in events:
            if hand is not None and event.handedness not in {hand.handedness, "both"}:
                continue

            if not allow_actions:
                continue

            if event.name == "throw" and event.phase == "start":
                direction = event.velocity
                if abs(direction[0]) + abs(direction[1]) < 1e-4:
                    direction = self.last_velocity
                projectile = self.orb.throw(direction)
            elif event.name in {"swipe_left", "swipe_right"} and event.phase == "start":
                swipe_direction = event.name
            elif event.name == "two_hand_shield" and event.phase == "start":
                shield_activated = self.shield.activate()

        if allow_actions:
            self.orb.update_projectiles(dt, width, height)
            self.shield.update(dt, self.aim)

        return PlayerUpdateResult(
            gesture_label=gesture_label,
            projectile=projectile,
            swipe_direction=swipe_direction,
            shield_activated=shield_activated,
            pinch_active=pinch_active,
        )
