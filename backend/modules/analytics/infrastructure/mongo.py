"""MongoDB implementation of analytics read-model queries."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from backend.config import CLASS_NAMES
from backend.shared.infrastructure.database import diagnoses_collection, frames_collection, sessions_collection, videos_collection


class MongoAnalyticsReadModel:
    def dashboard(self, scope: dict[str, Any]) -> dict[str, Any]:
        classes = list(frames_collection().aggregate([
            {"$match": scope}, {"$unwind": "$detections"},
            {"$group": {"_id": "$detections.class_name", "count": {"$sum": 1}}},
        ]))
        by_name = {row["_id"]: row["count"] for row in classes if row.get("_id")}
        for name in CLASS_NAMES.values():
            by_name.setdefault(name, 0)
        return {
            "total_videos": videos_collection().count_documents(scope),
            "total_frames": frames_collection().count_documents(scope),
            "total_detections": sum(by_name.values()),
            "detections_by_class": by_name,
            "recent_videos": list(videos_collection().find(scope).sort("created_at", -1).limit(5)),
        }

    def detections_over_time(self, scope: dict[str, Any], *, days: int) -> dict[str, Any]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        rows = frames_collection().aggregate([
            {"$match": {**scope, "created_at": {"$gte": since}}}, {"$unwind": "$detections"},
            {"$group": {"_id": {"date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}}, "class_name": "$detections.class_name"}, "count": {"$sum": 1}}},
            {"$sort": {"_id.date": 1}},
        ])
        trend: dict[str, dict[str, int]] = {}
        for row in rows:
            trend.setdefault(row["_id"]["date"], {})[row["_id"]["class_name"]] = row["count"]
        for values in trend.values():
            for name in CLASS_NAMES.values(): values.setdefault(name, 0)
        return {"days": days, "trend": trend}

    def by_class(self, scope: dict[str, Any]) -> dict[str, Any]:
        rows = list(frames_collection().aggregate([
            {"$match": scope}, {"$unwind": "$detections"},
            {"$group": {"_id": {"class_id": "$detections.class_id", "class_name": "$detections.class_name"}, "count": {"$sum": 1}, "avg_confidence": {"$avg": "$detections.confidence"}, "max_confidence": {"$max": "$detections.confidence"}}},
            {"$sort": {"count": -1}},
        ]))
        classes = [{"class_id": r["_id"]["class_id"], "class_name": r["_id"]["class_name"], "count": r["count"], "avg_confidence": round(r["avg_confidence"], 4), "max_confidence": round(r["max_confidence"], 4)} for r in rows]
        found = {item["class_id"] for item in classes}
        classes.extend({"class_id": cid, "class_name": name, "count": 0, "avg_confidence": 0.0, "max_confidence": 0.0} for cid, name in CLASS_NAMES.items() if cid not in found)
        return {"classes": classes}

    def daily(self, scope: dict[str, Any], *, days: int) -> dict[str, Any]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        rows = frames_collection().aggregate([
            {"$match": {**scope, "created_at": {"$gte": since}}},
            {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}}, "frames": {"$sum": 1}, "detections": {"$sum": {"$size": {"$ifNull": ["$detections", []]}}}, "unique_classes": {"$addToSet": "$detections.class_name"}}}, {"$sort": {"_id": 1}},
        ])
        daily = []
        for row in rows:
            classes = {item for group in row["unique_classes"] for item in (group if isinstance(group, list) else [group]) if item}
            daily.append({"date": row["_id"], "frames": row["frames"], "detections": row["detections"], "unique_classes": sorted(classes)})
        return {"daily": daily}

    def sessions(self, scope: dict[str, Any]) -> dict[str, Any]:
        collection = sessions_collection()
        totals = list(collection.aggregate([{"$match": scope}, {"$group": {"_id": None, "total_frames": {"$sum": "$total_frames_captured"}, "total_detections": {"$sum": "$total_detections"}, "avg_frames_per_session": {"$avg": "$total_frames_captured"}}}]))
        total = totals[0] if totals else {}
        return {"total_sessions": collection.count_documents(scope), "active_sessions": collection.count_documents({**scope, "active": True}), "total_frames_captured": total.get("total_frames", 0), "total_detections": total.get("total_detections", 0), "avg_frames_per_session": round(total.get("avg_frames_per_session", 0), 1)}

    def user_summaries(self) -> list[dict[str, Any]]:
        sources = ((videos_collection(), "videos"), (frames_collection(), "frames"), (sessions_collection(), "live_sessions"), (diagnoses_collection(), "diagnoses"))
        users: dict[str, dict[str, Any]] = {}
        for collection, count_key in sources:
            for row in collection.aggregate([{"$match": {"user_id": {"$ne": None}}}, {"$group": {"_id": "$user_id", "name": {"$first": "$user_name"}, "email": {"$first": "$user_email"}, "role": {"$first": "$user_role"}, count_key: {"$sum": 1}, "active_sessions": {"$sum": {"$cond": [{"$eq": ["$active", True]}, 1, 0]}} if count_key == "live_sessions" else {"$sum": 0}}}]):
                item = users.setdefault(row["_id"], {"user_id": row["_id"], "name": None, "email": None, "role": None, "videos": 0, "frames": 0, "live_sessions": 0, "active_sessions": 0, "diagnoses": 0})
                for key in ("name", "email", "role"):
                    item[key] = item[key] or row.get(key)
                item[count_key] += row.get(count_key, 0); item["active_sessions"] += row.get("active_sessions", 0)
        return sorted(users.values(), key=lambda item: sum(item[key] for key in ("videos", "frames", "live_sessions", "diagnoses")), reverse=True)

    def activity(self, user_id: str, *, limit: int) -> dict[str, Any]:
        query = {"user_id": user_id}
        return {"recent_videos": list(videos_collection().find(query).sort("created_at", -1).limit(limit)), "recent_frames": list(frames_collection().find(query).sort("created_at", -1).limit(limit)), "recent_sessions": list(sessions_collection().find(query).sort("started_at", -1).limit(limit)), "recent_diagnoses": list(diagnoses_collection().find(query).sort("created_at", -1).limit(limit))}
