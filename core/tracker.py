from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple
import urllib.request

import cv2
import mediapipe as mp
import numpy as np

import config


@dataclass
class HandData:
    handedness: str
    confidence: float
    landmarks_px: Dict[int, Tuple[float, float, float]]
    bbox: Tuple[int, int, int, int]
    palm_center: Tuple[float, float]
    centroid: Tuple[float, float]
    area_ratio: float


class HandTracker:
    def __init__(self) -> None:
        self.backend = ""
        self.hands = None
        self.landmarker = None
        self._image_cls = None
        self._image_format = None

        if hasattr(mp, "solutions") and hasattr(mp.solutions, "hands"):
            self.mp_hands = mp.solutions.hands
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=config.MAX_HANDS,
                min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
                min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
            )
            self.backend = "solutions"
            return

        try:
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision
        except Exception as exc:
            raise RuntimeError(
                "MediaPipe backend not available. Install a full mediapipe build."
            ) from exc

        model_path = self._ensure_task_model()
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.IMAGE,
            num_hands=config.MAX_HANDS,
            min_hand_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=config.MIN_TRACKING_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self._image_cls = mp.Image
        self._image_format = mp.ImageFormat.SRGB
        self.backend = "tasks"

    def _ensure_task_model(self) -> Path:
        model_path = Path(config.HAND_TASK_MODEL_PATH)
        if model_path.exists():
            return model_path
        model_path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(config.HAND_TASK_MODEL_URL, str(model_path))
        return model_path

    def process(self, frame_bgr: cv2.typing.MatLike) -> List[HandData]:
        if self.backend == "solutions":
            return self._process_solutions(frame_bgr)
        return self._process_tasks(frame_bgr)

    def _process_solutions(self, frame_bgr: cv2.typing.MatLike) -> List[HandData]:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        result = self.hands.process(frame_rgb)
        if not result.multi_hand_landmarks or not result.multi_handedness:
            return []
        packed = []
        for lm_list, handed in zip(result.multi_hand_landmarks, result.multi_handedness):
            packed.append((lm_list.landmark, handed.classification[0].label, float(handed.classification[0].score)))
        return self._pack_hands(frame_bgr, packed)

    def _process_tasks(self, frame_bgr: cv2.typing.MatLike) -> List[HandData]:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = self._image_cls(image_format=self._image_format, data=frame_rgb)
        result = self.landmarker.detect(mp_image)
        if not result.hand_landmarks:
            return []

        packed = []
        for idx, landmarks in enumerate(result.hand_landmarks):
            handedness = "Unknown"
            confidence = 0.0
            if idx < len(result.handedness) and result.handedness[idx]:
                category = result.handedness[idx][0]
                handedness = category.category_name or "Unknown"
                confidence = float(category.score or 0.0)
            packed.append((landmarks, handedness, confidence))
        return self._pack_hands(frame_bgr, packed)

    def _pack_hands(
        self,
        frame_bgr: cv2.typing.MatLike,
        packed_hands: List[tuple[object, str, float]],
    ) -> List[HandData]:
        h, w = frame_bgr.shape[:2]
        hands_data: List[HandData] = []
        for landmarks_raw, handedness, confidence in packed_hands:
            landmarks: Dict[int, Tuple[float, float, float]] = {}
            points = []
            for idx, lm in enumerate(landmarks_raw):
                px = float(np.clip(lm.x * w, 0, w - 1))
                py = float(np.clip(lm.y * h, 0, h - 1))
                pz = float(lm.z)
                landmarks[idx] = (px, py, pz)
                points.append((px, py))

            pts = np.asarray(points, dtype=np.float32)
            x_min, y_min = np.min(pts, axis=0)
            x_max, y_max = np.max(pts, axis=0)
            bbox = (
                int(x_min),
                int(y_min),
                int(max(1.0, x_max - x_min)),
                int(max(1.0, y_max - y_min)),
            )
            area_ratio = float((bbox[2] * bbox[3]) / (w * h))

            palm_ids = [0, 5, 9, 13, 17]
            palm_points = np.asarray([landmarks[i][:2] for i in palm_ids], dtype=np.float32)
            palm_center = palm_points.mean(axis=0)
            centroid = pts.mean(axis=0)

            hands_data.append(
                HandData(
                    handedness=handedness,
                    confidence=confidence,
                    landmarks_px=landmarks,
                    bbox=bbox,
                    palm_center=(float(palm_center[0]), float(palm_center[1])),
                    centroid=(float(centroid[0]), float(centroid[1])),
                    area_ratio=area_ratio,
                )
            )
        return hands_data

    def close(self) -> None:
        if self.backend == "solutions" and self.hands is not None:
            self.hands.close()
        if self.backend == "tasks" and self.landmarker is not None:
            self.landmarker.close()
