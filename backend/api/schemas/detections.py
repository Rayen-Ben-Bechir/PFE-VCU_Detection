"""Request and response DTOs for the maintenance map."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from backend.models import Detection, GPSData

RepairStatus = Literal["unrepaired", "repaired"]


class MaterialInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    quantity: float = Field(ge=0)
    unit: str = Field(min_length=1, max_length=50)


class RepairUpdate(BaseModel):
    repair_status: RepairStatus
    repaired_at: datetime | None = None
    duration_hours: float | None = Field(default=None, ge=0)
    materials: list[MaterialInput] = Field(default_factory=list)
    equipment: list[str] = Field(default_factory=list)
    labor_hours: float | None = Field(default=None, ge=0)
    estimated_cost: float | None = Field(default=None, ge=0)
    actual_cost: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def repaired_entries_need_a_timestamp(self):
        if self.repair_status == "repaired" and self.repaired_at is None:
            raise ValueError("repaired_at is required when repair_status is repaired")
        return self


class MapDetectionItem(BaseModel):
    id: str
    module: str = "road_damage"
    class_name: str
    confidence: float
    gps: GPSData
    created_at: datetime
    needs_review: bool = False
    repair_status: RepairStatus = "unrepaired"


class MapDetectionsOut(BaseModel):
    items: list[MapDetectionItem] = Field(default_factory=list)


class DetectionDetailOut(BaseModel):
    id: str
    module: str = "road_damage"
    video_id: str | None = None
    session_id: str | None = None
    frame_number: int = 0
    image_url: str | None = None
    image_path: str | None = None
    gps: GPSData | None = None
    detections: list[Detection] = Field(default_factory=list)
    class_name: str | None = None
    confidence: float | None = None
    created_at: datetime
    needs_review: bool = False
    repair_status: RepairStatus = "unrepaired"
    repair: dict[str, Any] | None = None
    diagnosis: dict[str, Any] | None = None


class RepairOut(BaseModel):
    id: str
    repair_status: RepairStatus
    repair: dict[str, Any] | None = None
    updated_at: datetime
