"""MongoDB repositories for diagnosis feature."""
from __future__ import annotations

from typing import Any

from backend.shared.infrastructure.database import diagnoses_collection, frames_collection, validate_object_id


class MongoDiagnosisRepository:
    def find_for_frame(self, frame_id: str) -> dict[str, Any] | None:
        return diagnoses_collection().find_one({"frame_id": frame_id})


class MongoDiagnosisFrameRepository:
    def get_frame(self, frame_id: str) -> dict[str, Any] | None:
        return frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})
