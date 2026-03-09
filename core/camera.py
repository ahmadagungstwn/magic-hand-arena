from __future__ import annotations

import cv2

import config


class CameraModule:
    def __init__(self) -> None:
        self.cap: cv2.VideoCapture | None = None

    def start(self) -> bool:
        self.cap = cv2.VideoCapture(config.CAMERA_INDEX)
        if not self.cap.isOpened():
            return False
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
        return True

    def read(self) -> cv2.typing.MatLike | None:
        if self.cap is None:
            return None
        ok, frame = self.cap.read()
        if not ok:
            return None
        if config.MIRROR_FRAME:
            frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (config.PROCESS_WIDTH, config.PROCESS_HEIGHT))
        return frame

    def release(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
