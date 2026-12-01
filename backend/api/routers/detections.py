from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from ...models import FrameOut, RepairUpdate
from ...services.auth import User, current_user, is_admin
from ...store import store


router = APIRouter(prefix="/api/detections", tags=["detections"])


def _gps(gps: dict | None) -> dict[str, float] | None:
    """Expose a single public GPS shape whatever the capture source used."""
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
    return {"lat": lat, "lng": lng}


def _can_access_frame(frame: FrameOut, user: User) -> bool:
    if is_admin(user):
        return True
    if frame.session_id:
        try:
            return store.get_session(frame.session_id).get("user_id") in (None, user.user_id)
        except KeyError:
            return False
    try:
        return store.get_video(frame.video_id).user_id in (None, user.user_id)
    except KeyError:
        return False


def _camera_frame_as_frame(camera_frame: dict) -> FrameOut:
    session = store.get_session(camera_frame["session_id"])
    return FrameOut(
        frame_id=camera_frame["frame_id"],
        video_id=f'camera:{camera_frame["session_id"]}',
        session_id=camera_frame["session_id"],
        frame_number=camera_frame["frame_number"],
        image_path=camera_frame["image_path"],
        annotated_image_path=camera_frame["image_path"],
        detections=camera_frame.get("detections", []),
        created_at=camera_frame["created_at"],
        gps=camera_frame.get("gps"),
        user_id=session.get("user_id"),
    )


def _get_frame(frame_id: str, user: User) -> FrameOut:
    try:
        frame = store.get_frame(frame_id)
    except KeyError:
        try:
            frame = _camera_frame_as_frame(store.get_camera_frame(frame_id))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Detection not found") from exc
    if not _can_access_frame(frame, user):
        # Avoid revealing whether an inaccessible frame exists.
        raise HTTPException(status_code=404, detail="Detection not found")
    return frame


def _all_authorized_frames(user: User) -> list[FrameOut]:
    frames: list[FrameOut] = []
    for item in store.list_frames():
        try:
            frame = store.get_frame(item.frame_id)
        except KeyError:
            continue
        if _can_access_frame(frame, user):
            frames.append(frame)
    for session in store.list_sessions():
        if not is_admin(user) and session.get("user_id") not in (None, user.user_id):
            continue
        for item in store.list_camera_frames(session["session_id"]):
            frames.append(_camera_frame_as_frame(item))
    return frames


def _selected_detection(frame: FrameOut, class_name: str | None) -> Any | None:
    matches = [d for d in frame.detections if not class_name or d.class_name == class_name]
    return max(matches, key=lambda d: d.confidence, default=None)


def _map_item(frame: FrameOut, class_name: str | None = None) -> dict | None:
    detection = _selected_detection(frame, class_name)
    if not detection:
        return None
    diagnosis = store.get_diagnosis(frame.frame_id)
    repair = store.get_repair(frame.frame_id) or {}
    condition = diagnosis.condition if diagnosis else None
    return {
        "id": frame.frame_id,
        "module": "street_signs",
        "class_name": detection.class_name,
        "sign_type": diagnosis.sign_type if diagnosis and diagnosis.sign_type else detection.class_name,
        "condition": condition or "unknown",
        "confidence": detection.confidence,
        "needs_review": bool(diagnosis.needs_human_repair) if diagnosis else False,
        "gps": _gps(frame.gps),
        "created_at": frame.created_at,
        "repair_status": repair.get("repair_status", "unrepaired"),
    }


@router.get("/map")
def map_detections(
    min_lng: float = Query(..., ge=-180, le=180),
    min_lat: float = Query(..., ge=-90, le=90),
    max_lng: float = Query(..., ge=-180, le=180),
    max_lat: float = Query(..., ge=-90, le=90),
    class_name: str | None = None,
    condition: str | None = None,
    repair_status: str | None = None,
    user: User = Depends(current_user),
) -> dict:
    if min_lng > max_lng or min_lat > max_lat:
        raise HTTPException(status_code=422, detail="Minimum map bounds must not exceed maximum bounds")
    items = []
    for frame in _all_authorized_frames(user):
        item = _map_item(frame, class_name)
        if not item or not item["gps"]:
            continue
        gps = item["gps"]
        if not (min_lat <= gps["lat"] <= max_lat and min_lng <= gps["lng"] <= max_lng):
            continue
        if condition and item["condition"] != condition:
            continue
        if repair_status and item["repair_status"] != repair_status:
            continue
        items.append(item)
    items.sort(key=lambda item: item["created_at"], reverse=True)
    return {"items": items}


@router.get("/{frame_id}")
def detection_detail(frame_id: str, user: User = Depends(current_user)) -> dict:
    frame = _get_frame(frame_id, user)
    diagnosis = store.get_diagnosis(frame_id)
    repair = store.get_repair(frame_id)
    primary = _selected_detection(frame, None)
    return {
        "id": frame.frame_id,
        "module": "street_signs",
        "frame": frame.model_dump(),
        "image_url": f"/api/frames/{frame.frame_id}/image",
        "gps": _gps(frame.gps),
        "created_at": frame.created_at,
        "detections": [item.model_dump() for item in frame.detections],
        "class_name": primary.class_name if primary else None,
        "confidence": primary.confidence if primary else None,
        "diagnosis": diagnosis.model_dump() if diagnosis else None,
        "sign_type": diagnosis.sign_type if diagnosis and diagnosis.sign_type else (primary.class_name if primary else None),
        "condition": diagnosis.condition if diagnosis else None,
        "condition_percentages": diagnosis.condition_percentages if diagnosis else {},
        "needs_review": bool(diagnosis.needs_human_repair) if diagnosis else False,
        "repair": repair,
        "repair_status": (repair or {}).get("repair_status", "unrepaired"),
    }


@router.patch("/{frame_id}/repair")
def update_repair(frame_id: str, payload: RepairUpdate, user: User = Depends(current_user)) -> dict:
    _get_frame(frame_id, user)
    repair = (store.get_repair(frame_id) or {}).copy()
    repair.update(payload.model_dump(exclude_none=True))
    repair.update({
        "frame_id": frame_id,
        "repaired_by": user.user_id,
        "updated_at": datetime.now(timezone.utc),
    })
    if payload.repair_status == "repaired" and "repaired_at" not in repair:
        repair["repaired_at"] = datetime.now(timezone.utc)
    return store.save_repair(frame_id, repair)
