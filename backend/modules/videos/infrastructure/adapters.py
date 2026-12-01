"""MongoDB, storage, GPS, and inference adapters for video processing."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np

from backend.shared.infrastructure.database import frames_collection, validate_object_id, videos_collection
from backend.models import Detection, DetectionNormalized, GPSData
from backend.shared.infrastructure.gps import get_location
from backend.services.predictor import predict_video_stream
from backend.shared.infrastructure.storage import (
    delete_frame_folder,
    delete_video_files,
    get_video_info,
    save_filtered_frame,
    save_label_file,
    save_uploaded_gpx,
    save_uploaded_video,
)


class MongoVideoRepository:
    def create(self, document: dict[str, Any]) -> dict[str, Any]:
        result = videos_collection().insert_one(document)
        return {**document, "_id": result.inserted_id}

    def find_by_id(self, video_id: str) -> dict[str, Any] | None:
        return videos_collection().find_one({"_id": validate_object_id(video_id, "video_id")})

    def list(self, query: dict[str, Any], *, skip: int, limit: int) -> list[dict[str, Any]]:
        return list(videos_collection().find(query).sort("created_at", -1).skip(skip).limit(limit))

    def set_status(self, video_id: str, status: str, error_message: str | None = None) -> None:
        values: dict[str, Any] = {"status": status}
        if error_message is not None:
            values["error_message"] = error_message
        videos_collection().update_one({"_id": validate_object_id(video_id, "video_id")}, {"$set": values})

    def delete(self, video_id: str) -> None:
        videos_collection().delete_one({"_id": validate_object_id(video_id, "video_id")})


class MongoFrameRepository:
    def create(self, document: dict[str, Any]) -> None:
        frames_collection().insert_one(document)

    def delete_for_video(self, video_id: str) -> None:
        frames_collection().delete_many({"video_id": video_id})


class LocalVideoStorage:
    def save_video(self, content: bytes, filename: str) -> Path:
        return save_uploaded_video(content, filename)

    def save_gpx(self, content: bytes, filename: str) -> Path:
        return save_uploaded_gpx(content, filename)

    def get_video_info(self, video_path: str) -> tuple[float, int]:
        return get_video_info(video_path)

    def save_frame(self, frame: np.ndarray, video_id: str, frame_number: int) -> Path:
        return save_filtered_frame(frame, video_id, frame_number)

    def save_labels(self, video_id: str, frame_number: int, detections: list[DetectionNormalized]) -> Path:
        return save_label_file(video_id, frame_number, detections)

    def delete_video(self, video_path: str) -> None:
        delete_video_files(video_path)

    def delete_frames(self, video_id: str) -> None:
        delete_frame_folder(video_id)


class YoloDetectionEngine:
    def stream_video(self, video_path: str) -> Iterator[tuple[int, np.ndarray, list[Detection], float, int]]:
        yield from predict_video_stream(video_path)


class SystemLocationProvider:
    async def get_location(self) -> GPSData:
        return await get_location()
