from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cv2
from ultralytics import YOLO

from ..config import settings
from ..models import DiagnosisOut, FrameOut
from ..store import store

_model: YOLO | None = None
_cache: dict[str, DiagnosisOut] = {}


def _is_fresh(created_at: datetime, *, max_age: timedelta) -> bool:
    """Treat MongoDB's timezone-naive UTC values as UTC when reading them."""
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - created_at < max_age


def _get_model() -> YOLO:
    global _model
    if _model is None:
        if not settings.classify_model.exists():
            raise FileNotFoundError(f"Classification model not found: {settings.classify_model}")
        _model = YOLO(str(settings.classify_model))
    return _model


def _error(frame: FrameOut, message: str) -> DiagnosisOut:
    sign_type = frame.detections[0].class_name if frame.detections else None
    return DiagnosisOut(frame_id=frame.frame_id, status="error", sign_type=sign_type, disclaimer=message, model_name=str(settings.classify_model), created_at=datetime.now(timezone.utc))


def diagnose(frame: FrameOut, force: bool = False) -> DiagnosisOut:
    image_path = Path(frame.image_path)
    if not image_path.exists():
        image_path = Path(frame.annotated_image_path)
    if not image_path.exists():
        return _error(frame, "The saved frame image does not exist.")

    image_hash = hashlib.sha256(image_path.read_bytes()).hexdigest()
    cache_key = f"{frame.frame_id}:{image_hash}:{settings.classify_model}"
    cached = _cache.get(cache_key)
    if cached and not force and _is_fresh(cached.created_at, max_age=timedelta(hours=168)):
        return cached.model_copy(update={"cached": True})
    persisted = store.get_diagnosis(frame.frame_id)
    if persisted and not force and persisted.model_name == str(settings.classify_model):
        _cache[cache_key] = persisted
        return persisted.model_copy(update={"cached": True})

    try:
        image = cv2.imread(str(image_path))
        if image is None:
            return _error(frame, "The saved frame could not be read.")
        height, width = image.shape[:2]
        crops: list[tuple[str, object]] = []
        for detection in frame.detections:
            x1 = max(0, min(width - 1, int(detection.x1)))
            y1 = max(0, min(height - 1, int(detection.y1)))
            x2 = max(x1 + 1, min(width, int(detection.x2)))
            y2 = max(y1 + 1, min(height, int(detection.y2)))
            crop = image[y1:y2, x1:x2]
            if crop.size:
                crops.append((detection.class_name, crop))
        if not crops:
            crops = [("unknown", image)]

        model = _get_model()
        signs = []
        totals: dict[str, float] = {}
        for sign_type, crop in crops:
            prediction = model.predict(source=crop, imgsz=224, device=settings.device, verbose=False)[0]
            names = prediction.names
            probabilities = prediction.probs.data.cpu().tolist()
            scores = {str(names[index]): round(float(value) * 100, 2) for index, value in enumerate(probabilities)}
            label = str(names[int(prediction.probs.top1)])
            confidence = round(float(prediction.probs.top1conf) * 100, 2)
            for name, value in scores.items():
                totals[name] = totals.get(name, 0.0) + value
            signs.append({"sign_type": sign_type, "condition": label, "confidence": confidence, "condition_percentages": scores})

        count = len(signs)
        percentages = {name: round(value / count, 2) for name, value in totals.items()}
        condition = max(percentages, key=percentages.get)
        result = DiagnosisOut(
            frame_id=frame.frame_id,
            status="completed",
            sign_type=signs[0]["sign_type"],
            condition=condition,
            condition_percentages=percentages,
            needs_human_repair=condition == "damaged",
            confidence=percentages[condition],
            signs=signs,
            disclaimer="Classification result; human verification is recommended before repair decisions.",
            model_name=str(settings.classify_model),
            created_at=datetime.now(timezone.utc),
        )
        _cache[cache_key] = result
        store.save_diagnosis(result)
        return result
    except Exception as exc:
        return _error(frame, f"Condition classification failed: {exc}")
