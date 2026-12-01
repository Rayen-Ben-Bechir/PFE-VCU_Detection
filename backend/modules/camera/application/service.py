"""Live-camera session and frame-processing use cases."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId

from backend.models import AuthenticatedUser, GPSData
from backend.modules.camera.domain.contracts import CameraRepository, LiveFrameProcessor, LocationProvider
from backend.shared.domain.errors import NotFoundError


@dataclass
class LiveSession:
    session_id: str
    user: AuthenticatedUser
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    frame_count: int = 0
    detection_count: int = 0
    gps_track: list[GPSData] = field(default_factory=list)
    active: bool = True


class CameraService:
    def __init__(self, sessions: CameraRepository, processor: LiveFrameProcessor, location: LocationProvider) -> None:
        self.sessions, self.processor, self.location = sessions, processor, location
        self.active: dict[str, LiveSession] = {}

    def start(self, user: AuthenticatedUser) -> LiveSession:
        state = LiveSession(str(ObjectId()), user)
        self.active[state.session_id] = state
        self.sessions.create_session({"_id": ObjectId(state.session_id), **self._owner_fields(user), "started_at": state.started_at, "total_frames_captured": 0, "total_detections": 0, "gps_track": [], "active": True})
        return state

    def stop(self, session_id: str) -> None:
        state = self.active.pop(session_id, None)
        if state:
            state.active = False
        self.sessions.finish_session(session_id)

    async def process_frame(self, state: LiveSession, image_bytes: bytes, client_gps: dict[str, Any] | None = None) -> dict[str, Any]:
        result = await asyncio.to_thread(self.processor.process, image_bytes, state.session_id, state.frame_count)
        if not result["saved"]:
            return {"type": "update", "session_id": state.session_id, "frame_number": state.frame_count, "detections": [item.model_dump(mode="json") for item in result["detections"]], "valid_detections": result["valid_detections"], "saved": False, "reason": "does not meet filter criteria"}
        gps = self._client_gps(client_gps) if client_gps else await self.location.get_location()
        self.sessions.create_frame({"session_id": state.session_id, "frame_number": state.frame_count, "image_path": result["path"], "gps": gps.model_dump(), "gps_location": {"type": "Point", "coordinates": [gps.lng, gps.lat]}, "detections": [item.model_dump() for item in result["detections"]], "repair_status": "unrepaired", "created_at": datetime.now(timezone.utc), **self._owner_fields(state.user)})
        frame_number = state.frame_count
        state.frame_count += 1; state.detection_count += len(result["detections"])
        if gps.lat != 0.0 or gps.lng != 0.0: state.gps_track.append(gps)
        self.sessions.update_session(state.session_id, {"total_frames_captured": state.frame_count, "total_detections": state.detection_count, "gps_track": [item.model_dump() for item in state.gps_track]})
        return {"type": "result", "session_id": state.session_id, "frame_number": frame_number, "num_detections": len(result["detections"]), "detections": [item.model_dump(mode="json") for item in result["detections"]], "saved": True, "image_path": result["path"], "gps": gps.model_dump(mode="json")}

    @staticmethod
    def _client_gps(value: dict[str, Any]) -> GPSData:
        return GPSData(lat=float(value["lat"]), lng=float(value["lng"]), alt=float(value["alt"]) if value.get("alt") is not None else None, accuracy=float(value["accuracy"]) if value.get("accuracy") is not None else None, timestamp=datetime.now(timezone.utc))

    def session(self, session_id: str) -> dict[str, Any]:
        value = self.sessions.get_session(session_id)
        if value is None: raise NotFoundError("Session not found")
        return value

    def list_sessions(self, user: AuthenticatedUser) -> list[dict[str, Any]]:
        return self.sessions.list_sessions({} if user.is_admin else {"user_id": user.user_id})

    def frames(self, session_id: str, *, skip: int, limit: int) -> list[dict[str, Any]]:
        return self.sessions.list_frames(session_id, skip=skip, limit=limit)

    @staticmethod
    def _owner_fields(user: AuthenticatedUser) -> dict[str, Any]:
        return {"user_id": user.user_id, "user_name": user.name, "user_email": user.email, "user_role": user.role}
