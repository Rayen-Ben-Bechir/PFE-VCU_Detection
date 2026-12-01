"""MongoDB read model for prediction status and summaries."""
from __future__ import annotations

from typing import Any

from backend.shared.infrastructure.database import frames_collection, validate_object_id, videos_collection


class MongoPredictionReadRepository:
    def get_video(self, video_id: str) -> dict[str, Any] | None:
        return videos_collection().find_one({"_id": validate_object_id(video_id, "video_id")})

    def summary(self, video_id: str) -> dict[str, Any]:
        frames = frames_collection()
        totals = list(frames.aggregate([{"$match": {"video_id": video_id}}, {"$group": {"_id": None, "frames_saved": {"$sum": 1}, "total_detections": {"$sum": {"$size": {"$ifNull": ["$detections", []]}}}}}]))
        row = totals[0] if totals else {"frames_saved": 0, "total_detections": 0}
        by_class = {item["_id"]: item["count"] for item in frames.aggregate([{"$match": {"video_id": video_id}}, {"$unwind": "$detections"}, {"$group": {"_id": "$detections.class_name", "count": {"$sum": 1}}}]) if item.get("_id")}
        return {**row, "detections_by_class": by_class}
