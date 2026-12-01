"""Read use cases for completed video detections."""
from __future__ import annotations

from typing import Any, Protocol

from backend.shared.domain.errors import NotFoundError


class PredictionReadRepository(Protocol):
    def get_video(self, video_id: str) -> dict[str, Any] | None: ...
    def summary(self, video_id: str) -> dict[str, Any]: ...


class PredictionQueryService:
    def __init__(self, repository: PredictionReadRepository) -> None:
        self.repository = repository

    def status(self, video_id: str) -> dict[str, Any]:
        video = self.repository.get_video(video_id)
        if video is None:
            raise NotFoundError("Video not found")
        return video

    def summary(self, video_id: str) -> dict[str, Any]:
        video = self.status(video_id)
        return {"video": video, "summary": self.repository.summary(video_id)}
