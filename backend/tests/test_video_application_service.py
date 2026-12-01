"""Unit tests for video use cases with no database, model, or disk access."""
from __future__ import annotations

from pathlib import Path
import unittest

import numpy as np

from backend.models import AuthenticatedUser, Detection, GPSData
from backend.modules.videos.application.service import VideoApplicationService
from backend.modules.videos.domain.commands import UploadVideoCommand


class FakeVideos:
    def __init__(self):
        self.documents: dict[str, dict] = {}
        self.statuses: list[tuple[str, str, str | None]] = []

    def create(self, document):
        created = {**document, "_id": "video-1"}
        self.documents["video-1"] = created
        return created

    def find_by_id(self, video_id):
        return self.documents.get(video_id)

    def list(self, query, *, skip, limit):
        return list(self.documents.values())[skip:skip + limit]

    def set_status(self, video_id, status, error_message=None):
        self.statuses.append((video_id, status, error_message))

    def delete(self, video_id):
        self.documents.pop(video_id, None)


class FakeFrames:
    def __init__(self):
        self.documents = []
        self.deleted_for = []

    def create(self, document):
        self.documents.append(document)

    def delete_for_video(self, video_id):
        self.deleted_for.append(video_id)


class FakeStorage:
    def __init__(self):
        self.deleted_videos = []
        self.deleted_frames = []

    def save_video(self, content, filename): return Path("/tmp") / filename
    def save_gpx(self, content, filename): return Path("/tmp") / filename
    def get_video_info(self, video_path): return 30.0, 10
    def save_frame(self, frame, video_id, frame_number): return Path("/tmp") / f"{frame_number}.jpg"
    def save_labels(self, video_id, frame_number, detections): return Path("/tmp") / f"{frame_number}.txt"
    def delete_video(self, video_path): self.deleted_videos.append(video_path)
    def delete_frames(self, video_id): self.deleted_frames.append(video_id)


class FakeDetector:
    def stream_video(self, video_path):
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        detection = Detection(class_id=0, class_name="pothole", confidence=0.9, x1=25, y1=70, x2=50, y2=90)
        yield 0, frame, [detection], 30.0, 10


class FakeLocation:
    async def get_location(self):
        return GPSData(lat=36.8, lng=10.1)


class VideoApplicationServiceTests(unittest.IsolatedAsyncioTestCase):
    def make_service(self):
        return VideoApplicationService(FakeVideos(), FakeFrames(), FakeStorage(), FakeDetector(), FakeLocation())

    async def test_upload_creates_owned_video_document(self):
        service = self.make_service()
        user = AuthenticatedUser(user_id="user-1", name="Rayen", email="rayen@example.test")

        video = await service.upload(UploadVideoCommand(filename="road.mp4", content=b"data", user=user))

        self.assertEqual(video["status"], "uploaded")
        self.assertEqual(video["user_id"], "user-1")
        self.assertEqual(video["frame_count"], 10)

    async def test_processing_persists_only_valid_detected_frames(self):
        service = self.make_service()
        video = {"filepath": "/tmp/road.mp4", "user_id": "user-1"}

        saved = await service.process("video-1", video)

        self.assertEqual(saved, 1)
        self.assertEqual(len(service.frames.documents), 1)
        self.assertEqual(service.videos.statuses[-1], ("video-1", "done", None))
