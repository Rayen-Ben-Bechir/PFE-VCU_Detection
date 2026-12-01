"""Ports for querying and serving saved detection frames."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol


class FrameRepository(Protocol):
    def list_visible(self, query: dict[str, Any], *, skip: int, limit: int) -> list[dict[str, Any]]: ...
    def get(self, frame_id: str) -> dict[str, Any] | None: ...


class FrameImageStore(Protocol):
    def resolve_image(self, stored_path: str) -> Path: ...
