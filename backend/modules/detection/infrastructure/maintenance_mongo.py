"""MongoDB persistence for the maintenance-map use cases."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pymongo import ReturnDocument

from backend.shared.infrastructure.database import diagnoses_collection, frames_collection, validate_object_id


class MongoMaintenanceRepository:
    def list_map(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        return list(frames_collection().find(query).sort("created_at", -1))

    def get(self, frame_id: str) -> dict[str, Any] | None:
        return frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})

    def diagnosis(self, frame_id: str) -> dict[str, Any] | None:
        return diagnoses_collection().find_one({"frame_id": frame_id})

    def save_repair(self, frame_id: str, repair: dict[str, Any], updated_at: datetime) -> dict[str, Any] | None:
        return frames_collection().find_one_and_update(
            {"_id": validate_object_id(frame_id, "frame_id")},
            {"$set": {"repair_status": repair["repair_status"], "repair": repair, "updated_at": updated_at}},
            return_document=ReturnDocument.AFTER,
        )
