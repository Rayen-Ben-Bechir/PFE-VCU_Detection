"""Local filesystem implementation of the frame image-store port."""
from __future__ import annotations

from pathlib import Path

from backend.config import FRAMES_DB_DIR
from backend.shared.domain.errors import AccessDeniedError, NotFoundError


class LocalFrameImageStore:
    def resolve_image(self, stored_path: str) -> Path:
        path = Path(stored_path)
        if not path.exists():
            raise NotFoundError("Frame image file not found")
        try:
            path.resolve().relative_to(FRAMES_DB_DIR.resolve())
        except ValueError as exc:
            raise AccessDeniedError("Invalid frame image path") from exc
        return path
