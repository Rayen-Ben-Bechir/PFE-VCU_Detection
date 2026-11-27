"""
YOLO prediction service — runs inference on videos and single frames.
"""
import cv2
import numpy as np
from pathlib import Path
from typing import Optional
from ultralytics import YOLO
from backend.config import (
    MODEL_PATH, CONFIDENCE_THRESHOLD, IMAGE_SIZE, DEVICE, VID_STRIDE,
    CLASS_NAMES,
)
from backend.models import Detection

# Lazy-loaded model singleton
_model: Optional[YOLO] = None


def get_model() -> YOLO:
    global _model
    if _model is None:
        model_path = str(MODEL_PATH)
        if not Path(model_path).exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        print(f"[YOLO] Loading model: {model_path}")
        _model = YOLO(model_path)
    return _model


def predict_image(image: np.ndarray) -> list[Detection]:
    """
    Run YOLO inference on a single image (numpy array, BGR from OpenCV).
    Returns a list of Detection objects.
    """
    model = get_model()
    results = model.predict(
        source=image,
        imgsz=IMAGE_SIZE,
        conf=CONFIDENCE_THRESHOLD,
        device=DEVICE,
        verbose=False,
    )
    return _extract_detections(results)


def predict_video_stream(video_path: str):
    """
    Generator that yields (frame_index, frame_image, detections) for each
    processed frame of a video file. Skips frames based on VID_STRIDE.
    """
    model = get_model()
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Process only every VID_STRIDE-th frame
        if frame_idx % VID_STRIDE == 0:
            results = model.predict(
                source=frame,
                imgsz=IMAGE_SIZE,
                conf=CONFIDENCE_THRESHOLD,
                device=DEVICE,
                verbose=False,
            )
            detections = _extract_detections(results)
            yield frame_idx, frame, detections, fps, total_frames

        frame_idx += 1

    cap.release()


def _extract_detections(results) -> list[Detection]:
    """Extract Detection objects from YOLO results."""
    detections = []
    for r in results:
        if r.boxes is None:
            continue
        for box in r.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0]]
            detections.append(Detection(
                class_id=cls_id,
                class_name=CLASS_NAMES.get(cls_id, f"class_{cls_id}"),
                confidence=round(conf, 4),
                x1=round(x1, 2),
                y1=round(y1, 2),
                x2=round(x2, 2),
                y2=round(y2, 2),
            ))
    return detections