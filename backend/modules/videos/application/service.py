"""Application services for the video lifecycle.

No FastAPI request/response objects or MongoDB collection calls belong here.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.models import AuthenticatedUser
from backend.modules.identity.infrastructure.jwt import owner_fields
from backend.services.filter import filter_detections_by_area, normalize_detection, should_keep_frame
from backend.services.gpx import get_gps_for_frame, parse_gpx_points
from backend.services.visualizer import draw_detections
from backend.modules.videos.domain.commands import UploadVideoCommand
from backend.modules.videos.domain.contracts import (
    DetectionEngine,
    FrameRepository,
    LocationProvider,
    VideoRepository,
    VideoStorage,
)


class VideoApplicationService:
    def __init__(
        self,
        videos: VideoRepository,
        frames: FrameRepository,
        storage: VideoStorage,
        detector: DetectionEngine,
        location: LocationProvider,
    ) -> None:
        self.videos = videos
        self.frames = frames
        self.storage = storage
        self.detector = detector
        self.location = location

    async def upload(self, command: UploadVideoCommand) -> dict[str, Any]:
        if not command.filename:
            raise ValueError("No filename provided")
        if command.gpx_filename and not command.gpx_filename.lower().endswith(".gpx"):
            raise ValueError("GPX file must have a .gpx extension")

        saved_path = self.storage.save_video(command.content, command.filename)
        try:
            gpx_path = (
                self.storage.save_gpx(command.gpx_content or b"", command.gpx_filename)
                if command.gpx_filename
                else None
            )
            fps, frame_count = self.storage.get_video_info(str(saved_path))
            gps = await self.location.get_location()
            return self.videos.create({
                "filename": command.filename,
                "filepath": str(saved_path),
                "status": "uploaded",
                "fps": fps,
                "frame_count": frame_count,
                "gps": gps.model_dump(),
                "gpx_path": str(gpx_path) if gpx_path else None,
                "gps_source": "gpx" if gpx_path else "server_fallback",
                "error_message": None,
                "created_at": datetime.now(timezone.utc),
                **owner_fields(command.user),
            })
        except Exception:
            self.storage.delete_video(str(saved_path))
            raise

    def get(self, video_id: str) -> dict[str, Any] | None:
        return self.videos.find_by_id(video_id)

    def list_for(self, query: dict[str, Any], *, skip: int, limit: int) -> list[dict[str, Any]]:
        return self.videos.list(query, skip=skip, limit=limit)

    def delete(self, video_id: str) -> None:
        video = self.videos.find_by_id(video_id)
        if video is None:
            raise LookupError("Video not found")
        # Keep the database record if filesystem deletion fails; the caller can
        # safely retry instead of losing the only reference to orphaned data.
        self.storage.delete_video(video["filepath"])
        self.storage.delete_frames(video_id)
        self.frames.delete_for_video(video_id)
        self.videos.delete(video_id)

    def start_processing(self, video_id: str) -> None:
        self.videos.set_status(video_id, "processing")

    async def process(self, video_id: str, video: dict[str, Any]) -> int:
        """Process a video after it has been marked as processing.

        This is intentionally queue-agnostic; the current API runs it in an
        in-process task, while a future worker can invoke the same use case.
        """
        try:
            gpx_points = None
            if video.get("gpx_path"):
                try:
                    gpx_points = parse_gpx_points(Path(video["gpx_path"]))
                except Exception as exc:
                    print(f"[GPX] Could not parse {video['gpx_path']}: {exc}")

            saved_count = 0
            for frame_idx, frame, detections, fps, total_frames in self.detector.stream_video(video["filepath"]):
                height, width = frame.shape[:2]
                if not should_keep_frame(detections, width, height):
                    continue

                valid_detections = filter_detections_by_area(detections, width, height)
                image_path = self.storage.save_frame(
                    draw_detections(frame, valid_detections), video_id, frame_idx
                )
                self.storage.save_labels(
                    video_id,
                    frame_idx,
                    [normalize_detection(item, width, height) for item in valid_detections],
                )
                if gpx_points:
                    gps = get_gps_for_frame(
                        gpx_points,
                        frame_number=frame_idx,
                        total_frames=total_frames or 1,
                        fps=fps or 1.0,
                        start_time=next((point.timestamp for point in gpx_points if point.timestamp), None),
                    )
                else:
                    gps = await self.location.get_location()

                self.frames.create({
                    "video_id": video_id,
                    "frame_number": frame_idx,
                    "image_path": str(image_path),
                    "gps": gps.model_dump(),
                    "gps_location": {
                        "type": "Point",
                        "coordinates": [gps.lng, gps.lat],
                    },
                    "detections": [item.model_dump() for item in valid_detections],
                    "repair_status": "unrepaired",
                    "created_at": datetime.now(timezone.utc),
                    "session_id": None,
                    **owner_fields(AuthenticatedUser(
                        user_id=video.get("user_id"), name=video.get("user_name"),
                        email=video.get("user_email"), role=video.get("user_role"),
                    )),
                })
                saved_count += 1

            self.videos.set_status(video_id, "done")
            return saved_count
        except Exception as exc:
            self.videos.set_status(video_id, "error", str(exc))
            raise
