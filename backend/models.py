"""
Pydantic schemas for request/response validation.
"""
from datetime import datetime
from typing import Optional, Literal, Any

from bson import ObjectId
from pydantic import BaseModel, Field, model_validator


class GPSData(BaseModel):
    lat: float = 0.0
    lng: float = 0.0
    alt: Optional[float] = None
    accuracy: Optional[float] = None
    timestamp: Optional[datetime] = None


class Detection(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float


class DetectionNormalized(BaseModel):
    """Normalized YOLO format (cx, cy, w, h) in 0-1 range."""

    class_id: int
    center_x: float
    center_y: float
    width: float
    height: float


class FrameOut(BaseModel):
    id: str = Field(alias="_id")
    video_id: Optional[str] = None
    frame_number: int
    image_path: str
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    session_id: Optional[str] = None
    gps: Optional[GPSData] = None
    detections: list[Detection] = []
    created_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}

    @model_validator(mode="before")
    @classmethod
    def coerce_object_id(cls, data):
        if isinstance(data, dict) and isinstance(data.get("_id"), ObjectId):
            data["_id"] = str(data["_id"])
        return data


class FrameListItem(BaseModel):
    """Lightweight data returned by the frame gallery endpoint.

    ``confidence`` is the highest YOLO confidence in the frame, so clients do
    not need to retrieve each frame's full list of bounding boxes.
    """

    id: str = Field(alias="_id")
    video_id: str = ""
    frame_number: int = 0
    image_path: str = ""
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    gps: Optional[GPSData] = None
    detection_count: int = 0
    classes_found: list[str] = []
    confidence: float = 0.0
    created_at: Optional[datetime] = None

    class Config:
        populate_by_name = True

    @model_validator(mode="before")
    @classmethod
    def coerce_object_id(cls, data):
        if isinstance(data, dict):
            # Mongo documents can be reused in the same request; response
            # serialization must not mutate them.
            data = data.copy()
            if isinstance(data.get("_id"), ObjectId):
                data["_id"] = str(data["_id"])

            detections = data.get("detections") or []
            if detections:
                data["detection_count"] = len(detections)
                data["classes_found"] = list(
                    dict.fromkeys(
                        detection.get("class_name")
                        for detection in detections
                        if isinstance(detection, dict) and detection.get("class_name")
                    )
                )
                data["confidence"] = max(
                    (
                        float(detection.get("confidence", 0.0))
                        for detection in detections
                        if isinstance(detection, dict)
                    ),
                    default=0.0,
                )
        return data


class DiagnosisAnalysis(BaseModel):
    damage_type: str
    severity_level: Literal["minor", "moderate", "severe"]
    repair_method: str
    material_list: list[str] = Field(default_factory=list)
    equipment_list: list[str] = Field(default_factory=list)
    labor_hours: float
    time_to_repair_hours: float
    estimated_cost_min: float
    estimated_cost_max: float
    currency: str = "USD"
    confidence_note: str
    safety_risk: Literal["low", "medium", "high"]
    reasoning_summary: str
    disclaimer: str
    requires_on_site_inspection: bool = True


class DiagnosisOut(DiagnosisAnalysis):
    id: str = Field(alias="_id")
    frame_id: str
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    image_hash: str
    model_name: str
    model_version: Optional[str] = None
    prompt_version: str
    region_hint: Optional[str] = None
    image_path: str
    status: str = "completed"
    latency_ms: Optional[int] = None
    token_usage: dict[str, int] = Field(default_factory=dict)
    expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}

    @model_validator(mode="before")
    @classmethod
    def coerce_object_id(cls, data):
        if isinstance(data, dict) and isinstance(data.get("_id"), ObjectId):
            data["_id"] = str(data["_id"])
        return data


class VideoOut(BaseModel):
    id: str = Field(alias="_id")
    filename: str
    filepath: str
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    status: str  # uploaded | processing | done | error
    fps: Optional[float] = None
    frame_count: Optional[int] = None
    gps: Optional[GPSData] = None
    gpx_path: Optional[str] = None
    gps_source: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}

    @model_validator(mode="before")
    @classmethod
    def coerce_object_id(cls, data):
        if isinstance(data, dict) and isinstance(data.get("_id"), ObjectId):
            data["_id"] = str(data["_id"])
        return data


class VideoListItem(BaseModel):
    id: str = Field(alias="_id")
    filename: str
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    status: str
    fps: Optional[float] = None
    frame_count: Optional[int] = None
    gps: Optional[GPSData] = None
    gpx_path: Optional[str] = None
    gps_source: Optional[str] = None
    created_at: datetime

    class Config:
        populate_by_name = True

    @model_validator(mode="before")
    @classmethod
    def coerce_object_id(cls, data):
        if isinstance(data, dict) and isinstance(data.get("_id"), ObjectId):
            data["_id"] = str(data["_id"])
        return data


class DashboardStats(BaseModel):
    total_videos: int = 0
    total_frames: int = 0
    total_detections: int = 0
    detections_by_class: dict[str, int] = {}
    recent_videos: list[VideoListItem] = []


class LiveSessionOut(BaseModel):
    id: str = Field(alias="_id")
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    started_at: datetime
    ended_at: Optional[datetime] = None
    total_frames_captured: int = 0
    total_detections: int = 0
    gps_track: list[GPSData] = []
    active: bool = True

    class Config:
        populate_by_name = True

    @model_validator(mode="before")
    @classmethod
    def coerce_object_id(cls, data):
        if isinstance(data, dict) and isinstance(data.get("_id"), ObjectId):
            data["_id"] = str(data["_id"])
        return data


class AuthenticatedUser(BaseModel):
    user_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    claims: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_admin(self) -> bool:
        role = (self.role or "").strip().lower()
        return role in {"admin", "superadmin", "administrator"} or bool(self.claims.get("admin"))


class UserSummary(BaseModel):
    user_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    videos: int = 0
    frames: int = 0
    live_sessions: int = 0
    active_sessions: int = 0
    diagnoses: int = 0


class UserActivityOut(BaseModel):
    user: UserSummary
    recent_videos: list[VideoListItem] = Field(default_factory=list)
    recent_frames: list[FrameListItem] = Field(default_factory=list)
    recent_sessions: list[LiveSessionOut] = Field(default_factory=list)
    recent_diagnoses: list[DiagnosisOut] = Field(default_factory=list)
