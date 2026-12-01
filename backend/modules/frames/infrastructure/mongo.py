"""MongoDB implementation of the frame read port."""
from __future__ import annotations

from typing import Any

from backend.shared.infrastructure.database import frames_collection, validate_object_id


class MongoFrameRepository:
    def list_visible(self, query: dict[str, Any], *, skip: int, limit: int) -> list[dict[str, Any]]:
        return list(frames_collection().find(query).sort("created_at", -1).skip(skip).limit(limit))

    def get(self, frame_id: str) -> dict[str, Any] | None:
        return frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})
