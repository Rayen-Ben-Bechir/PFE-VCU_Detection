"""
Camera WebSocket route — real-time frame processing from live camera feed.
"""
import base64
import json
import time
from datetime import datetime, timezone

import cv2
import numpy as np
from bson import ObjectId
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, HTTPException

from backend.database import frames_collection, sessions_collection, validate_object_id
from backend.models import GPSData, LiveSessionOut
from backend.services.filter import filter_detections_by_area, should_keep_frame, normalize_detection
from backend.services.gps import get_location
from backend.services.predictor import predict_image
from backend.services.storage import save_filtered_frame, save_label_file
from backend.services.visualizer import draw_detections
from backend.services.auth import AuthenticatedUser, get_websocket_user, is_doc_owned_by_user, owner_fields, get_current_user

router = APIRouter(prefix="/api/camera", tags=["Camera"])

# ─── In-memory state ─────────────────────────────────────
active_sessions: dict[str, "SessionState"] = {}
MIN_FRAME_INTERVAL = 0.2  # max ~5 fps processing to avoid CPU overload


class SessionState:
    """Tracks the state of an active camera session."""

    def __init__(self, session_id: str, user: AuthenticatedUser):
        self.session_id = session_id
        self.user = user
        self.start_time = datetime.now(timezone.utc)
        self.frame_count = 0
        self.detection_count = 0
        self.gps_track: list[GPSData] = []
        self.active = True
        self.last_process_time = 0.0

    def to_doc(self) -> dict:
        return {
            "_id": validate_object_id(self.session_id, "session_id"),
            **owner_fields(self.user),
            "started_at": self.start_time,
            "total_frames_captured": self.frame_count,
            "total_detections": self.detection_count,
            "gps_track": [g.model_dump() for g in self.gps_track],
            "active": self.active,
        }


# ═══════════════════════════════════════════════════════════
#  WebSocket — live camera feed
# ═══════════════════════════════════════════════════════════
@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    try:
        current_user = get_websocket_user(websocket)
    except HTTPException:
        await websocket.close(code=4401)
        return

    session_id = str(ObjectId())
    session = SessionState(session_id, current_user)
    active_sessions[session_id] = session

    # Persist initial session document
    sessions_collection().insert_one(session.to_doc())

    try:
        while True:
            raw = await websocket.receive()

            if raw["type"] == "websocket.disconnect":
                break

            # ── Decode incoming frame ────────────────────
            client_gps = None
            if "bytes" in raw and raw["bytes"]:
                image_bytes = raw["bytes"]
            elif "text" in raw and raw["text"]:
                payload = json.loads(raw["text"])
                if "command" in payload:
                    if payload["command"] == "stop":
                        break
                    await websocket.send_json(
                        {"error": f"Unknown command: {payload['command']}"}
                    )
                    continue
                elif "image" in payload:
                    image_bytes = base64.b64decode(payload["image"])
                    # Extract optional GPS from client (browser/phone GPS is more accurate)
                    if "gps" in payload and isinstance(payload["gps"], dict):
                        client_gps = payload["gps"]
                else:
                    await websocket.send_json(
                        {"error": "No image data found in message"}
                    )
                    continue
            else:
                continue

            # ── Rate limiting ────────────────────────────
            now = time.time()
            if now - session.last_process_time < MIN_FRAME_INTERVAL:
                continue
            session.last_process_time = now

            # ── Process frame ────────────────────────────
            await _process_frame(session, image_bytes, websocket, current_user, client_gps)

    except WebSocketDisconnect:
        pass
    finally:
        # Mark session as ended
        session.active = False
        ended = datetime.now(timezone.utc)
        sessions_collection().update_one(
            {"_id": validate_object_id(session_id, "session_id")},
            {"$set": {"active": False, "ended_at": ended}},
        )
        active_sessions.pop(session_id, None)
        try:
            await websocket.close()
        except Exception:
            pass


async def _process_frame(
    session: SessionState,
    image_bytes: bytes,
    websocket: WebSocket,
    current_user: AuthenticatedUser,
    client_gps: dict | None = None,
) -> None:
    """Decode, infer, filter, annotate, save, and respond for a single frame.

    Args:
        session: The active camera session state.
        image_bytes: Raw JPEG bytes of the frame.
        websocket: The WebSocket connection to respond on.
        client_gps: Optional GPS data sent by the client (browser/phone).
                     Takes priority over server-side GPS.
    """

    # ── Decode JPEG ──────────────────────────────────────
    np_arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if frame is None:
        await websocket.send_json({"error": "Invalid image data"})
        return

    img_h, img_w = frame.shape[:2]

    # ── YOLO inference ───────────────────────────────────
    try:
        detections = predict_image(frame)
    except Exception as exc:
        await websocket.send_json({"error": f"Inference error: {exc}"})
        return

    # ── Filter by road area ──────────────────────────────
    valid_detections = filter_detections_by_area(detections, img_w, img_h)

    # ── Decide whether to keep this frame ────────────────
    if not should_keep_frame(detections, img_w, img_h):
        await websocket.send_json({
            "type": "update",
            "session_id": session.session_id,
            "frame_number": session.frame_count,
            "detections": [d.model_dump(mode="json") for d in detections],
            "valid_detections": len(valid_detections),
            "saved": False,
            "reason": "does not meet filter criteria",
        })
        return

    # ── Annotate frame with bounding boxes ───────────────
    annotated_frame = draw_detections(frame, valid_detections)

    # ── Save annotated frame image ───────────────────────
    try:
        file_path = save_filtered_frame(annotated_frame, session.session_id, session.frame_count)
    except Exception as exc:
        await websocket.send_json({"error": f"Failed to save frame: {exc}"})
        return

    # ── Save YOLO-format label file ──────────────────────
    try:
        norm_dets = [normalize_detection(d, img_w, img_h) for d in valid_detections]
        save_label_file(session.session_id, session.frame_count, norm_dets)
    except Exception as exc:
        print(f"[Camera] Warning: failed to save label file: {exc}")

    # ── Capture GPS location ─────────────────────────────
    # Client GPS (browser/phone) is more accurate — use it if available
    if client_gps and "lat" in client_gps and "lng" in client_gps:
        gps = GPSData(
            lat=float(client_gps["lat"]),
            lng=float(client_gps["lng"]),
            alt=float(client_gps["alt"]) if client_gps.get("alt") is not None else None,
            accuracy=float(client_gps["accuracy"]) if client_gps.get("accuracy") is not None else None,
            timestamp=datetime.now(timezone.utc),
        )
    else:
        try:
            gps = await get_location()
        except Exception:
            gps = GPSData()

    # ── Store in MongoDB ─────────────────────────────────
    record = {
        "session_id": session.session_id,
        "frame_number": session.frame_count,
        "image_path": str(file_path),
        "gps": gps.model_dump() if gps else None,
        "detections": [d.model_dump() for d in valid_detections],
        "created_at": datetime.now(timezone.utc),
        **owner_fields(current_user),
    }
    frames_collection().insert_one(record)

    # ── Update session counters ──────────────────────────
    session.frame_count += 1
    session.detection_count += len(valid_detections)
    if gps and (gps.lat != 0.0 or gps.lng != 0.0):
        session.gps_track.append(gps)

    sessions_collection().update_one(
        {"_id": validate_object_id(session.session_id, "session_id")},
        {"$set": {
            "total_frames_captured": session.frame_count,
            "total_detections": session.detection_count,
            "gps_track": [g.model_dump() for g in session.gps_track],
        }},
    )

    # ── Send result to client ────────────────────────────
    await websocket.send_json({
        "type": "result",
        "session_id": session.session_id,
        "frame_number": session.frame_count - 1,
        "num_detections": len(valid_detections),
        "detections": [d.model_dump(mode="json") for d in valid_detections],
        "saved": True,
        "image_path": str(file_path),
        "gps": gps.model_dump(mode="json") if gps else None,
    })
# ═══════════════════════════════════════════════════════════

@router.get("/status")
async def get_camera_status(current_user: AuthenticatedUser = Depends(get_current_user)):
    """Return currently active camera sessions."""
    active = []
    for sid, s in active_sessions.items():
        if s.active and (current_user.is_admin or s.user.user_id == current_user.user_id):
            active.append({
                "session_id": sid,
                "start_time": s.start_time.isoformat(),
                "frame_count": s.frame_count,
                "detection_count": s.detection_count,
            })
    return {"active_sessions_count": len(active), "active_sessions": active}


@router.get("/sessions")
async def list_sessions(current_user: AuthenticatedUser = Depends(get_current_user)):
    """List all historical camera sessions (latest first)."""
    query = {} if current_user.is_admin else {"user_id": current_user.user_id}
    docs = sessions_collection().find(query).sort("started_at", -1).limit(50)
    return [LiveSessionOut(**d).model_dump(mode="json") for d in docs]


@router.get("/sessions/{session_id}")
async def get_session(session_id: str, current_user: AuthenticatedUser = Depends(get_current_user)):
    """Get details for a single camera session."""
    doc = sessions_collection().find_one({"_id": validate_object_id(session_id, "session_id")})
    if not doc:
        raise HTTPException(404, "Session not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this session")
    return LiveSessionOut(**doc).model_dump(mode="json")


@router.get("/sessions/{session_id}/frames")
async def get_session_frames(
    session_id: str,
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Get saved frames for a specific camera session."""
    session_doc = sessions_collection().find_one({"_id": validate_object_id(session_id, "session_id")})
    if not session_doc:
        raise HTTPException(404, "Session not found")
    if not is_doc_owned_by_user(session_doc, current_user):
        raise HTTPException(403, "You do not have access to this session")

    docs = (
        frames_collection()
        .find({"session_id": session_id})
        .sort("frame_number", 1)
        .skip(skip)
        .limit(limit)
    )
    results = []
    for f in docs:
        results.append({
            "id": str(f["_id"]),
            "frame_number": f["frame_number"],
            "image_path": f["image_path"],
            "gps": f.get("gps"),
            "detections": f.get("detections", []),
            "created_at": f.get("created_at"),
        })
    return results


@router.post("/sessions/{session_id}/stop")
async def stop_session(session_id: str, current_user: AuthenticatedUser = Depends(get_current_user)):
    """Manually stop an active camera session."""
    session = active_sessions.get(session_id)
    if not session or not session.active:
        raise HTTPException(404, "Session not found or already stopped")
    if not current_user.is_admin and session.user.user_id != current_user.user_id:
        raise HTTPException(403, "You do not have access to this session")

    session.active = False
    ended = datetime.now(timezone.utc)
    sessions_collection().update_one(
        {"_id": validate_object_id(session_id, "session_id")},
        {"$set": {"active": False, "ended_at": ended}},
    )
    active_sessions.pop(session_id, None)
    return {"message": "Session stopped", "session_id": session_id}
