"""HTTP API for the GPS maintenance map and repair tracking."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.schemas.detections import (
    DetectionDetailOut,
    MapDetectionItem,
    MapDetectionsOut,
    RepairOut,
    RepairUpdate,
)
from backend.models import AuthenticatedUser
from backend.modules.detection.infrastructure import MongoMaintenanceRepository
from backend.modules.identity.infrastructure.jwt import get_current_user, is_doc_owned_by_user

router = APIRouter(prefix="/api/detections", tags=["Maintenance"])


def get_maintenance_repository() -> MongoMaintenanceRepository:
    return MongoMaintenanceRepository()


def _map_item(frame: dict[str, Any], class_name: str | None) -> MapDetectionItem | None:
    detections = [item for item in frame.get("detections", []) if isinstance(item, dict)]
    if class_name:
        detections = [item for item in detections if item.get("class_name") == class_name]
    if not detections:
        return None
    selected = max(detections, key=lambda item: float(item.get("confidence", 0)))
    gps = frame.get("gps")
    if not isinstance(gps, dict) or "lat" not in gps or "lng" not in gps:
        return None
    return MapDetectionItem(
        id=str(frame["_id"]),
        module=frame.get("module", "road_damage"),
        class_name=selected.get("class_name", "unknown"),
        confidence=float(selected.get("confidence", 0)),
        gps=gps,
        created_at=frame["created_at"],
        needs_review=bool(frame.get("needs_review", False)),
        repair_status=frame.get("repair_status", "unrepaired"),
    )


def _map_query(
    min_lng: float, min_lat: float, max_lng: float, max_lat: float,
    class_name: str | None, repair_status: str | None, user: AuthenticatedUser,
) -> dict[str, Any]:
    query: dict[str, Any] = {
        "gps.lat": {"$gte": min_lat, "$lte": max_lat},
        "gps.lng": {"$gte": min_lng, "$lte": max_lng},
        "detections.0": {"$exists": True},
    }
    if class_name:
        query["detections.class_name"] = class_name
    if repair_status == "repaired":
        query["repair_status"] = "repaired"
    elif repair_status == "unrepaired":
        # Existing frames created before this feature have no status and are
        # intentionally treated as awaiting repair.
        query["$or"] = [{"repair_status": "unrepaired"}, {"repair_status": {"$exists": False}}]
    if not user.is_admin:
        query["user_id"] = user.user_id
    return query


@router.get("/map", response_model=MapDetectionsOut)
async def list_map_detections(
    min_lng: float = Query(..., ge=-180, le=180),
    min_lat: float = Query(..., ge=-90, le=90),
    max_lng: float = Query(..., ge=-180, le=180),
    max_lat: float = Query(..., ge=-90, le=90),
    class_name: str | None = Query(None, min_length=1),
    repair_status: str | None = Query(None, pattern="^(unrepaired|repaired)$"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: MongoMaintenanceRepository = Depends(get_maintenance_repository),
):
    if min_lng > max_lng or min_lat > max_lat:
        raise HTTPException(422, "Minimum map bounds must not exceed maximum bounds")
    frames = repository.list_map(_map_query(
        min_lng, min_lat, max_lng, max_lat, class_name, repair_status, current_user
    ))
    return MapDetectionsOut(items=[item for frame in frames if (item := _map_item(frame, class_name))])


@router.get("/{frame_id}", response_model=DetectionDetailOut)
async def get_detection(
    frame_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: MongoMaintenanceRepository = Depends(get_maintenance_repository),
):
    frame = repository.get(frame_id)
    if frame is None:
        raise HTTPException(404, "Frame not found")
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")
    diagnosis = repository.diagnosis(frame_id)
    if diagnosis:
        diagnosis = {key: value for key, value in diagnosis.items() if key != "_id"}
    detections = [item for item in frame.get("detections", []) if isinstance(item, dict)]
    primary_detection = max(detections, key=lambda item: float(item.get("confidence", 0)), default=None)
    return DetectionDetailOut(
        id=str(frame["_id"]),
        module=frame.get("module", "road_damage"),
        video_id=frame.get("video_id"),
        session_id=frame.get("session_id"),
        frame_number=frame.get("frame_number", 0),
        image_url=f"/api/frames/{frame_id}/image" if frame.get("image_path") else None,
        image_path=frame.get("image_path"),
        gps=frame.get("gps"),
        detections=detections,
        class_name=primary_detection.get("class_name") if primary_detection else None,
        confidence=float(primary_detection.get("confidence", 0)) if primary_detection else None,
        created_at=frame["created_at"],
        needs_review=bool(frame.get("needs_review", False)),
        repair_status=frame.get("repair_status", "unrepaired"),
        repair=frame.get("repair"),
        diagnosis=diagnosis,
    )


@router.patch("/{frame_id}/repair", response_model=RepairOut)
async def save_repair(
    frame_id: str,
    payload: RepairUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: MongoMaintenanceRepository = Depends(get_maintenance_repository),
):
    frame = repository.get(frame_id)
    if frame is None:
        raise HTTPException(404, "Frame not found")
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")
    now = datetime.now(timezone.utc)
    repair = payload.model_dump(mode="python")
    repair["repaired_by"] = current_user.user_id
    repair["updated_at"] = now
    updated = repository.save_repair(frame_id, repair, now)
    if updated is None:  # Defensive: document could be deleted between reads.
        raise HTTPException(404, "Frame not found")
    return RepairOut(id=str(updated["_id"]), repair_status=updated["repair_status"], repair=updated.get("repair"), updated_at=updated["updated_at"])
