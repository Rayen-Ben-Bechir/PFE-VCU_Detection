"""Frame read use cases, independent of FastAPI and MongoDB."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.modules.frames.domain.contracts import FrameImageStore, FrameRepository
from backend.shared.domain.errors import NotFoundError


class FrameService:
    def __init__(self, frames: FrameRepository, images: FrameImageStore) -> None:
        self.frames = frames
        self.images = images

    def list(self, query: dict[str, Any], *, skip: int, limit: int) -> list[dict[str, Any]]:
        return self.frames.list_visible(query, skip=skip, limit=limit)

    def get(self, frame_id: str) -> dict[str, Any]:
        frame = self.frames.get(frame_id)
        if frame is None:
            raise NotFoundError("Frame not found")
        return frame

    def image_path(self, frame: dict[str, Any]) -> Path:
        stored_path = frame.get("image_path")
        if not stored_path:
            raise NotFoundError("Frame image not available")
        return self.images.resolve_image(stored_path)
