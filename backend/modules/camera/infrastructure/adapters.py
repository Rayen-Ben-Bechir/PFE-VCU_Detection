"""MongoDB, OpenCV/YOLO, storage, and GPS adapters for camera processing."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import cv2
import numpy as np

from backend.modules.detection.infrastructure.yolo import YoloDetectionEngine
from backend.models import GPSData
from backend.services.filter import filter_detections_by_area, normalize_detection, should_keep_frame
from backend.services.visualizer import draw_detections
from backend.shared.infrastructure.database import frames_collection, sessions_collection, validate_object_id
from backend.shared.infrastructure.gps import get_location
from backend.shared.infrastructure.storage import save_filtered_frame, save_label_file


class MongoCameraRepository:
    def create_session(self, document: dict[str, Any]) -> None:
        sessions_collection().insert_one(document)

    def finish_session(self, session_id: str) -> None:
        sessions_collection().update_one({"_id": validate_object_id(session_id, "session_id")}, {"$set": {"active": False, "ended_at": datetime.now(timezone.utc)}})

    def update_session(self, session_id: str, values: dict[str, Any]) -> None:
        sessions_collection().update_one({"_id": validate_object_id(session_id, "session_id")}, {"$set": values})

    def list_sessions(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        return list(sessions_collection().find(query).sort("started_at", -1).limit(50))

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        return sessions_collection().find_one({"_id": validate_object_id(session_id, "session_id")})

    def list_frames(self, session_id: str, *, skip: int, limit: int) -> list[dict[str, Any]]:
        return list(frames_collection().find({"session_id": session_id}).sort("frame_number", 1).skip(skip).limit(limit))

    def create_frame(self, document: dict[str, Any]) -> None:
        frames_collection().insert_one(document)


class OpenCvLiveFrameProcessor:
    def __init__(self, detector: YoloDetectionEngine | None = None) -> None:
        self.detector = detector or YoloDetectionEngine()

    def process(self, image_bytes: bytes, session_id: str, frame_number: int) -> dict[str, Any]:
        frame = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("Invalid image data")
        height, width = frame.shape[:2]
        detections = self.detector.predict_image(frame)
        valid = filter_detections_by_area(detections, width, height)
        if not should_keep_frame(detections, width, height):
            return {"saved": False, "detections": detections, "valid_detections": len(valid)}
        path = save_filtered_frame(draw_detections(frame, valid), session_id, frame_number)
        save_label_file(session_id, frame_number, [normalize_detection(item, width, height) for item in valid])
        return {"saved": True, "detections": valid, "path": str(path)}


class SystemLocationProvider:
    async def get_location(self) -> GPSData:
        return await get_location()
