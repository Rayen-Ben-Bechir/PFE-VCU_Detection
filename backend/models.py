from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


VideoStatus = Literal["uploaded", "processing", "done", "error"]
# GPS records can come from GPX tracks or live-camera clients.  In addition to
# coordinates, persisted live records may include an optional altitude and an
# ISO-8601 timestamp, so they cannot be constrained to numeric values only.
GpsData = dict[str, float | str | None]


class DetectionBox(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float


class VideoCreateResponse(BaseModel):
    video_id: str
    filename: str
    filepath: str
    status: VideoStatus
    created_at: datetime


class VideoOut(BaseModel):
    video_id: str
    filename: str
    filepath: str
    status: VideoStatus
    created_at: datetime
    updated_at: datetime
    frame_count: int = 0
    error_message: Optional[str] = None
    user_id: Optional[str] = None
    gps: Optional[GpsData] = None
    gpx_path: Optional[str] = None
    gps_source: Optional[str] = None


class ProcessRequest(BaseModel):
    sample_every_sec: float | None = None
    confidence_threshold: float | None = None
    image_size: int | None = None
    device: str | None = None


class FrameOut(BaseModel):
    frame_id: str
    video_id: str
    frame_number: int
    image_path: str
    annotated_image_path: str
    detections: list[DetectionBox] = Field(default_factory=list)
    created_at: datetime
    gps: Optional[GpsData] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class FrameListItem(BaseModel):
    frame_id: str
    video_id: str
    frame_number: int
    detection_count: int
    image_path: str
    annotated_image_path: str
    classes_found: list[str] = Field(default_factory=list)
    gps: Optional[GpsData] = None
    session_id: Optional[str] = None


class ProcessSummary(BaseModel):
    video_id: str
    frames_seen: int
    frames_kept: int
    detections_found: int
    output_dir: str
    status: Literal["queued", "processing", "done", "error"]
    error_message: Optional[str] = None


class HealthOut(BaseModel):
    status: str
    storage: str
    mongo: str


class PredictionStatusOut(BaseModel):
    video_id: str
    status: VideoStatus
    frames_seen: int = 0
    frames_kept: int = 0
    detections_found: int = 0
    error_message: Optional[str] = None


class DashboardStats(BaseModel):
    videos: int
    frames: int
    detections: int
    classes: dict[str, int]


class DiagnosisOut(BaseModel):
    frame_id: str
    status: Literal["completed", "error", "unavailable"]
    sign_type: Optional[str] = None
    visibility: Optional[str] = None
    condition: Optional[str] = None
    condition_percentages: dict[str, float] = Field(default_factory=dict)
    needs_human_repair: Optional[bool] = None
    confidence: Optional[float] = None
    signs: list[dict[str, Any]] = Field(default_factory=list)
    disclaimer: str
    model_name: Optional[str] = None
    cached: bool = False
    created_at: datetime


class RepairMaterial(BaseModel):
    name: str = Field(min_length=1)
    quantity: float
    unit: str = Field(min_length=1)


class RepairUpdate(BaseModel):
    """Maintenance data shared by the map and the frame-detail screen."""

    # This is a PATCH payload: a client may update notes, costs, or materials
    # without also changing the repair workflow state.
    repair_status: Literal["unrepaired", "in_progress", "repaired"] | None = None
    repaired_at: datetime | None = None
    duration_hours: float | None = Field(default=None, ge=0)
    materials: list[RepairMaterial] | None = None
    equipment: list[str] | None = None
    labor_hours: float | None = Field(default=None, ge=0)
    estimated_cost: float | None = Field(default=None, ge=0)
    actual_cost: float | None = Field(default=None, ge=0)
    notes: str | None = None


class ErrorOut(BaseModel):
    detail: Any

