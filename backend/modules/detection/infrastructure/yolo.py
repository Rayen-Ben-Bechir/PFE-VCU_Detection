"""Ultralytics YOLO adapter used by detection use cases."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from backend.config import CLASS_NAMES, CONFIDENCE_THRESHOLD, DEVICE, IMAGE_SIZE, MODEL_PATH, VID_STRIDE
from backend.models import Detection


class YoloDetectionEngine:
    """Lazy model owner; keeps Ultralytics out of application services."""

    def __init__(self) -> None:
        self._model: YOLO | None = None

    def _model_instance(self) -> YOLO:
        if self._model is None:
            if not MODEL_PATH.exists():
                raise FileNotFoundError(f"Model not found: {MODEL_PATH}")
            self._model = YOLO(str(MODEL_PATH))
        return self._model

    def predict_image(self, image: np.ndarray) -> list[Detection]:
        results = self._model_instance().predict(
            source=image, imgsz=IMAGE_SIZE, conf=CONFIDENCE_THRESHOLD,
            device=DEVICE, verbose=False,
        )
        return self._extract(results)

    def stream_video(self, video_path: str) -> Iterator[tuple[int, np.ndarray, list[Detection], float, int]]:
        capture = cv2.VideoCapture(video_path)
        if not capture.isOpened():
            raise RuntimeError(f"Cannot open video: {video_path}")
        fps = capture.get(cv2.CAP_PROP_FPS)
        total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        index = 0
        try:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                if index % VID_STRIDE == 0:
                    results = self._model_instance().predict(
                        source=frame, imgsz=IMAGE_SIZE, conf=CONFIDENCE_THRESHOLD,
                        device=DEVICE, verbose=False,
                    )
                    yield index, frame, self._extract(results), fps, total_frames
                index += 1
        finally:
            capture.release()

    @staticmethod
    def _extract(results) -> list[Detection]:
        detections: list[Detection] = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                class_id = int(box.cls[0])
                x1, y1, x2, y2 = (float(value) for value in box.xyxy[0])
                detections.append(Detection(
                    class_id=class_id,
                    class_name=CLASS_NAMES.get(class_id, f"class_{class_id}"),
                    confidence=round(float(box.conf[0]), 4),
                    x1=round(x1, 2), y1=round(y1, 2),
                    x2=round(x2, 2), y2=round(y2, 2),
                ))
        return detections
