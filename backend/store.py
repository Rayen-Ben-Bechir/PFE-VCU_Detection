from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, Optional
from uuid import uuid4

from .models import DiagnosisOut, DetectionBox, FrameListItem, FrameOut, VideoOut
from .config import settings


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class VideoRecord:
    video_id: str
    filename: str
    filepath: str
    status: str
    created_at: datetime
    updated_at: datetime
    frame_count: int = 0
    error_message: str | None = None
    user_id: str | None = None
    gps: dict[str, float] | None = None
    gpx_path: str | None = None
    gps_source: str | None = None


@dataclass
class FrameRecord:
    frame_id: str
    video_id: str
    frame_number: int
    image_path: str
    annotated_image_path: str
    detections: list[DetectionBox] = field(default_factory=list)
    created_at: datetime = field(default_factory=now_utc)
    gps: dict[str, float] | None = None
    user_id: str | None = None
    session_id: str | None = None


class MemoryStore:
    def __init__(self) -> None:
        self._videos: Dict[str, VideoRecord] = {}
        self._frames: Dict[str, FrameRecord] = {}
        self._summaries: dict[str, dict] = {}
        self._diagnoses: dict[str, DiagnosisOut] = {}
        self._sessions: dict[str, dict] = {}
        self._camera_frames: dict[str, dict] = {}
        self._repairs: dict[str, dict] = {}

    def create_video(self, filename: str, filepath: str, user_id: str | None = None) -> VideoOut:
        video_id = uuid4().hex
        record = VideoRecord(
            video_id=video_id,
            filename=filename,
            filepath=filepath,
            status="uploaded",
            created_at=now_utc(),
            updated_at=now_utc(),
            user_id=user_id,
        )
        self._videos[video_id] = record
        return VideoOut(**asdict(record))

    def update_video(
        self,
        video_id: str,
        *,
        status: str | None = None,
        frame_count: int | None = None,
        error_message: str | None = None,
        gpx_path: str | None = None,
        gps_source: str | None = None,
    ) -> VideoOut:
        record = self._videos[video_id]
        if status is not None:
            record.status = status
        if frame_count is not None:
            record.frame_count = frame_count
        if error_message is not None:
            record.error_message = error_message
        if gpx_path is not None:
            record.gpx_path = gpx_path
        if gps_source is not None:
            record.gps_source = gps_source
        record.updated_at = now_utc()
        return VideoOut(**asdict(record))

    def get_video(self, video_id: str) -> VideoOut:
        return VideoOut(**asdict(self._videos[video_id]))

    def list_videos(self) -> list[VideoOut]:
        return [VideoOut(**asdict(video)) for video in sorted(self._videos.values(), key=lambda v: v.created_at, reverse=True)]

    def create_frame(
        self,
        *,
        video_id: str,
        frame_number: int,
        image_path: str,
        annotated_image_path: str,
        detections: list[DetectionBox],
        gps: dict[str, float] | None = None,
        user_id: str | None = None,
        session_id: str | None = None,
    ) -> FrameOut:
        frame_id = uuid4().hex
        record = FrameRecord(
            frame_id=frame_id,
            video_id=video_id,
            frame_number=frame_number,
            image_path=image_path,
            annotated_image_path=annotated_image_path,
            detections=detections,
            gps=gps,
            user_id=user_id,
            session_id=session_id,
        )
        self._frames[frame_id] = record
        return FrameOut(**asdict(record))

    def list_frames(self, video_id: str | None = None) -> list[FrameListItem]:
        frames = self._frames.values()
        if video_id is not None:
            frames = [frame for frame in frames if frame.video_id == video_id]
        ordered = sorted(frames, key=lambda f: (f.video_id, f.frame_number), reverse=True)
        return [
            FrameListItem(
                frame_id=frame.frame_id,
                video_id=frame.video_id,
                frame_number=frame.frame_number,
                detection_count=len(frame.detections),
                image_path=frame.image_path,
                annotated_image_path=frame.annotated_image_path,
                classes_found=sorted({d.class_name for d in frame.detections}),
                gps=frame.gps,
                session_id=frame.session_id,
            )
            for frame in ordered
        ]

    def get_frame(self, frame_id: str) -> FrameOut:
        return FrameOut(**asdict(self._frames[frame_id]))

    def iter_frames_for_video(self, video_id: str) -> Iterable[FrameRecord]:
        return [frame for frame in self._frames.values() if frame.video_id == video_id]

    def _frames_for_user(self, user_id: str | None = None) -> Iterable[FrameRecord]:
        """Return every frame for an owner, or all frames for an admin query."""
        if user_id is None:
            return self._frames.values()
        # Prefer the frame owner, but also support frames created before the
        # user_id field was persisted by resolving their video's owner.
        return [
            frame for frame in self._frames.values()
            if frame.user_id == user_id
            or (frame.user_id is None and self._videos.get(frame.video_id, None) and self._videos[frame.video_id].user_id == user_id)
        ]

    def stats(self, user_id: str | None = None) -> dict:
        counts: dict[str, int] = {}
        detections = 0
        frames = list(self._frames_for_user(user_id))
        for frame in frames:
            for detection in frame.detections:
                counts[detection.class_name] = counts.get(detection.class_name, 0) + 1
                detections += 1
        videos = self._videos.values() if user_id is None else (video for video in self._videos.values() if video.user_id == user_id)
        return {"videos": sum(1 for _ in videos), "frames": len(frames), "detections": detections, "classes": counts}

    def detection_timeline(self, user_id: str | None = None) -> list[dict]:
        buckets: dict[str, int] = {}
        for frame in self._frames_for_user(user_id):
            key = frame.created_at.date().isoformat()
            buckets[key] = buckets.get(key, 0) + len(frame.detections)
        return [{"date": key, "detections": buckets[key]} for key in sorted(buckets)]

    def daily_stats(self, user_id: str | None = None) -> list[dict]:
        return self.detection_timeline(user_id)

    def users_stats(self) -> list[dict]:
        grouped: dict[str, dict] = {}
        for video in self._videos.values():
            user_id = video.user_id or "anonymous"
            item = grouped.setdefault(user_id, {"user_id": user_id, "videos": 0, "frames": 0})
            item["videos"] += 1
            item["frames"] += video.frame_count
        return list(grouped.values())

    def user_activity(self, user_id: str) -> list[dict]:
        return [{"video_id": video.video_id, "filename": video.filename, "status": video.status, "created_at": video.created_at} for video in self._videos.values() if (video.user_id or "anonymous") == user_id]

    def delete_video(self, video_id: str) -> None:
        if video_id not in self._videos:
            raise KeyError(video_id)
        del self._videos[video_id]
        self._frames = {key: value for key, value in self._frames.items() if value.video_id != video_id}
        self._summaries.pop(video_id, None)

    def set_summary(self, video_id: str, summary: dict) -> None:
        self._summaries[video_id] = summary

    def get_summary(self, video_id: str) -> dict:
        return self._summaries.get(video_id, {})

    def save_diagnosis(self, diagnosis: DiagnosisOut) -> None:
        self._diagnoses[diagnosis.frame_id] = diagnosis

    def get_diagnosis(self, frame_id: str) -> DiagnosisOut | None:
        return self._diagnoses.get(frame_id)

    def create_session(self, user_id: str | None = None) -> dict:
        session_id = uuid4().hex
        record = {"session_id": session_id, "user_id": user_id, "started_at": now_utc(), "ended_at": None, "active": True, "total_frames_captured": 0, "total_detections": 0, "gps_track": []}
        self._sessions[session_id] = record
        return record.copy()

    def get_session(self, session_id: str) -> dict:
        if session_id not in self._sessions:
            raise KeyError(session_id)
        return self._sessions[session_id].copy()

    def list_sessions(self) -> list[dict]:
        return sorted((session.copy() for session in self._sessions.values()), key=lambda item: item["started_at"], reverse=True)

    def update_session(self, session_id: str, **changes) -> dict:
        if session_id not in self._sessions:
            raise KeyError(session_id)
        self._sessions[session_id].update(changes)
        return self._sessions[session_id].copy()

    def save_camera_frame(self, session_id: str, image_path: str, frame_number: int, detections: list[dict], gps: dict[str, float] | None = None) -> dict:
        frame_id = uuid4().hex
        record = {"frame_id": frame_id, "session_id": session_id, "frame_number": frame_number, "image_path": image_path, "detections": detections, "gps": gps, "created_at": now_utc()}
        self._camera_frames[frame_id] = record
        return record.copy()

    def list_camera_frames(self, session_id: str) -> list[dict]:
        return sorted((frame.copy() for frame in self._camera_frames.values() if frame["session_id"] == session_id), key=lambda item: item["frame_number"])

    def get_camera_frame(self, frame_id: str) -> dict:
        if frame_id not in self._camera_frames:
            raise KeyError(frame_id)
        return self._camera_frames[frame_id].copy()

    def get_repair(self, frame_id: str) -> dict | None:
        repair = self._repairs.get(frame_id)
        return repair.copy() if repair else None

    def save_repair(self, frame_id: str, repair: dict) -> dict:
        self._repairs[frame_id] = repair.copy()
        return repair.copy()


class MongoStore(MemoryStore):
    def __init__(self, client) -> None:
        super().__init__()
        self.db = client[settings.mongo_db]
        self.videos = self.db.videos
        self.frames = self.db.frames
        self.diagnoses = self.db.diagnoses
        self.sessions = self.db.live_sessions
        self.camera_frames = self.db.camera_frames
        self.repairs = self.db.detection_repairs
        self.summaries = self.db.processing_summaries
        self.videos.create_index("user_id")
        self.videos.create_index("created_at")
        self.frames.create_index([("video_id", 1), ("frame_number", 1)])
        self.diagnoses.create_index("frame_id", unique=True)
        self.sessions.create_index("user_id")
        self.camera_frames.create_index([("session_id", 1), ("frame_number", 1)])
        # GeoJSON coordinates are longitude then latitude.  This index powers
        # the viewport query used by the maintenance map.
        self.frames.create_index([("geo_location", "2dsphere")])
        self.camera_frames.create_index([("geo_location", "2dsphere")])
        self.repairs.create_index("frame_id", unique=True)

    def create_video(self, filename: str, filepath: str, user_id: str | None = None) -> VideoOut:
        video = super().create_video(filename, filepath, user_id)
        self.videos.insert_one({**video.model_dump(), "_id": video.video_id})
        return video

    def list_videos(self) -> list[VideoOut]:
        return [VideoOut(**{**doc, "video_id": str(doc.get("_id", doc.get("video_id")))}) for doc in self.videos.find().sort("created_at", -1)]

    def get_video(self, video_id: str) -> VideoOut:
        doc = self.videos.find_one({"_id": video_id})
        if not doc:
            raise KeyError(video_id)
        doc["video_id"] = str(doc.pop("_id", video_id))
        return VideoOut(**doc)

    def update_video(self, video_id: str, **kwargs) -> VideoOut:
        if video_id not in self._videos:
            current = self.get_video(video_id)
            self._videos[video_id] = VideoRecord(**current.model_dump())
        result = super().update_video(video_id, **kwargs)
        self.videos.update_one({"_id": video_id}, {"$set": result.model_dump()})
        return result

    def delete_video(self, video_id: str) -> None:
        if not self.videos.find_one({"_id": video_id}):
            raise KeyError(video_id)
        self.videos.delete_one({"_id": video_id})
        self.frames.delete_many({"video_id": video_id})
        self.summaries.delete_one({"video_id": video_id})
        self._videos.pop(video_id, None)

    def create_frame(self, **kwargs) -> FrameOut:
        frame = super().create_frame(**kwargs)
        document = {**frame.model_dump(), "_id": frame.frame_id}
        geo_location = _geo_location(frame.gps)
        if geo_location:
            document["geo_location"] = geo_location
        self.frames.insert_one(document)
        return frame

    def list_frames(self, video_id: str | None = None) -> list[FrameListItem]:
        query = {"video_id": video_id} if video_id else {}
        result = []
        for doc in self.frames.find(query).sort("frame_number", -1):
            detections = doc.get("detections", [])
            result.append(FrameListItem(frame_id=str(doc.get("_id")), video_id=doc["video_id"], frame_number=doc["frame_number"], detection_count=len(detections), image_path=doc["image_path"], annotated_image_path=doc["annotated_image_path"], classes_found=sorted({d["class_name"] for d in detections})))
        return result

    def get_frame(self, frame_id: str) -> FrameOut:
        doc = self.frames.find_one({"_id": frame_id})
        if not doc:
            raise KeyError(frame_id)
        doc["frame_id"] = str(doc.pop("_id", frame_id))
        return FrameOut(**doc)

    def set_summary(self, video_id: str, summary: dict) -> None:
        super().set_summary(video_id, summary)
        self.summaries.replace_one({"video_id": video_id}, {"video_id": video_id, **summary}, upsert=True)

    def get_summary(self, video_id: str) -> dict:
        doc = self.summaries.find_one({"video_id": video_id})
        if doc:
            doc.pop("_id", None)
            doc.pop("video_id", None)
            return doc
        return super().get_summary(video_id)

    def _frame_query_for_user(self, user_id: str | None) -> dict:
        if user_id is None:
            return {}
        video_ids = [doc["_id"] for doc in self.videos.find({"user_id": user_id}, {"_id": 1})]
        clauses = [{"user_id": user_id}]
        if video_ids:
            # This includes legacy frames which were saved without user_id.
            clauses.append({"video_id": {"$in": video_ids}})
        return {"$or": clauses}

    def stats(self, user_id: str | None = None) -> dict:
        docs = list(self.frames.find(self._frame_query_for_user(user_id), {"detections": 1}))
        counts: dict[str, int] = {}
        detections = 0
        for doc in docs:
            for detection in doc.get("detections", []):
                name = detection["class_name"]
                counts[name] = counts.get(name, 0) + 1
                detections += 1
        video_query = {} if user_id is None else {"user_id": user_id}
        return {"videos": self.videos.count_documents(video_query), "frames": len(docs), "detections": detections, "classes": counts}

    def detection_timeline(self, user_id: str | None = None) -> list[dict]:
        buckets: dict[str, int] = {}
        for doc in self.frames.find(self._frame_query_for_user(user_id), {"created_at": 1, "detections": 1}):
            created = doc.get("created_at")
            key = created.date().isoformat() if hasattr(created, "date") else str(created)[:10]
            buckets[key] = buckets.get(key, 0) + len(doc.get("detections", []))
        return [{"date": key, "detections": buckets[key]} for key in sorted(buckets)]

    def users_stats(self) -> list[dict]:
        return list(self.videos.aggregate([{"$group": {"_id": {"$ifNull": ["$user_id", "anonymous"]}, "videos": {"$sum": 1}, "frames": {"$sum": "$frame_count"}}}, {"$project": {"_id": 0, "user_id": "$_id", "videos": 1, "frames": 1}}]))

    def user_activity(self, user_id: str) -> list[dict]:
        return [{key: value for key, value in doc.items() if key != "_id"} for doc in self.videos.find({"user_id": user_id}, {"_id": 0, "video_id": 1, "filename": 1, "status": 1, "created_at": 1})]

    def save_diagnosis(self, diagnosis: DiagnosisOut) -> None:
        super().save_diagnosis(diagnosis)
        self.diagnoses.replace_one({"frame_id": diagnosis.frame_id}, diagnosis.model_dump(), upsert=True)

    def get_diagnosis(self, frame_id: str) -> DiagnosisOut | None:
        doc = self.diagnoses.find_one({"frame_id": frame_id})
        if not doc:
            return None
        doc.pop("_id", None)
        return DiagnosisOut(**doc)

    def create_session(self, user_id: str | None = None) -> dict:
        session = super().create_session(user_id)
        self.sessions.replace_one({"session_id": session["session_id"]}, session, upsert=True)
        return session

    def get_session(self, session_id: str) -> dict:
        doc = self.sessions.find_one({"session_id": session_id})
        if not doc:
            raise KeyError(session_id)
        doc.pop("_id", None)
        return doc

    def list_sessions(self) -> list[dict]:
        return [{key: value for key, value in doc.items() if key != "_id"} for doc in self.sessions.find().sort("started_at", -1)]

    def update_session(self, session_id: str, **changes) -> dict:
        session = self.get_session(session_id)
        session.update(changes)
        self.sessions.replace_one({"session_id": session_id}, session, upsert=True)
        return session

    def save_camera_frame(self, session_id: str, image_path: str, frame_number: int, detections: list[dict], gps: dict[str, float] | None = None) -> dict:
        frame = super().save_camera_frame(session_id, image_path, frame_number, detections, gps)
        document = frame.copy()
        geo_location = _geo_location(gps)
        if geo_location:
            document["geo_location"] = geo_location
        self.camera_frames.replace_one({"frame_id": frame["frame_id"]}, document, upsert=True)
        return frame

    def list_camera_frames(self, session_id: str) -> list[dict]:
        return [{key: value for key, value in doc.items() if key != "_id"} for doc in self.camera_frames.find({"session_id": session_id}).sort("frame_number", 1)]

    def get_camera_frame(self, frame_id: str) -> dict:
        doc = self.camera_frames.find_one({"frame_id": frame_id})
        if not doc:
            raise KeyError(frame_id)
        return {key: value for key, value in doc.items() if key != "_id"}

    def get_repair(self, frame_id: str) -> dict | None:
        doc = self.repairs.find_one({"frame_id": frame_id}, {"_id": 0})
        return doc or None

    def save_repair(self, frame_id: str, repair: dict) -> dict:
        self.repairs.replace_one({"frame_id": frame_id}, repair, upsert=True)
        return repair.copy()


def _geo_location(gps: dict | None) -> dict | None:
    """Normalize accepted GPS payloads to a MongoDB GeoJSON point."""
    if not gps:
        return None
    lat = gps.get("lat", gps.get("latitude"))
    lng = gps.get("lng", gps.get("longitude"))
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return None
    if not -90 <= lat <= 90 or not -180 <= lng <= 180:
        return None
    return {"type": "Point", "coordinates": [lng, lat]}


def create_store() -> MemoryStore:
    try:
        from pymongo import MongoClient
        client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=500)
        client.admin.command("ping")
        return MongoStore(client)
    except Exception:
        return MemoryStore()


store = create_store()

