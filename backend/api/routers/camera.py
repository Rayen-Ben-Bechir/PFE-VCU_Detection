from __future__ import annotations

import base64
from datetime import datetime, timezone
from uuid import uuid4

import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder

from ...config import DEFAULT_CLASS_NAMES, FRAMES_DIR, settings
from ...services.gps import get_server_location
from ...store import store
from ...services.auth import User, current_user, is_admin, user_from_token

_model = None


def _websocket_credentials(websocket: WebSocket) -> tuple[str | None, str | None]:
    """Return a bearer token and the subprotocol to negotiate, if any.

    Browsers cannot attach an Authorization header to a WebSocket handshake, so
    they send ``["jwt", access_token]`` as WebSocket subprotocols. Other
    clients can use the normal Authorization header.
    """
    authorization = websocket.headers.get("authorization")
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip(), None

    subprotocols = websocket.scope.get("subprotocols", [])
    for index, protocol in enumerate(subprotocols[:-1]):
        if protocol == "jwt" and subprotocols[index + 1].strip():
            return subprotocols[index + 1].strip(), "jwt"
    return None, None


router = APIRouter(prefix="/api/camera", tags=["camera"])
@router.get("/status")
def camera_status(user: User = Depends(current_user)) -> dict:
    return {"active_sessions": sum(1 for session in store.list_sessions() if session["active"])}


@router.get("/sessions")
def camera_sessions(user: User = Depends(current_user)) -> list[dict]:
    sessions = store.list_sessions()
    return sessions if user.role in settings.auth_admin_roles else [session for session in sessions if session.get("user_id") == user.user_id]


@router.get("/sessions/{session_id}")
def camera_session(session_id: str, user: User = Depends(current_user)) -> dict:
    try:
        session = store.get_session(session_id)
        if not is_admin(user) and session.get("user_id") != user.user_id:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    except KeyError:
        return {"detail": "Session not found"}


@router.get("/sessions/{session_id}/frames")
def camera_frames(session_id: str, user: User = Depends(current_user)) -> list:
    session = store.get_session(session_id)
    if not is_admin(user) and session.get("user_id") != user.user_id:
        raise HTTPException(status_code=404, detail="Session not found")
    return store.list_camera_frames(session_id)


@router.post("/sessions/{session_id}/stop")
def stop_session(session_id: str, user: User = Depends(current_user)) -> dict:
    try:
        store.get_session(session_id)
    except KeyError:
        return {"detail": "Session not found"}
    session = store.get_session(session_id)
    if not is_admin(user) and session.get("user_id") != user.user_id:
        raise HTTPException(status_code=404, detail="Session not found")
    return store.update_session(session_id, active=False, ended_at=datetime.now(timezone.utc))


@router.websocket("/ws")
async def camera_ws(websocket: WebSocket) -> None:
    token, accepted_subprotocol = _websocket_credentials(websocket)
    if settings.auth_required and not token:
        await websocket.close(code=1008, reason="Authentication required")
        return
    try:
        user = user_from_token(token) if token else None
    except Exception:
        await websocket.close(code=1008, reason="Invalid token")
        return
    await websocket.accept(subprotocol=accepted_subprotocol)
    session = store.create_session(user.user_id if user else None)
    session_id = session["session_id"]
    await websocket.send_json({"type": "session_started", "session_id": session_id})
    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break
            payload = message.get("bytes")
            gps = None
            if payload is None and message.get("text"):
                import json
                data = json.loads(message["text"])
                payload = base64.b64decode(data.get("image", "")) if data.get("image") else None
                gps = data.get("gps")
            if not payload:
                continue
            session = store.get_session(session_id)
            frame_number = session["total_frames_captured"] + 1
            store.update_session(session_id, total_frames_captured=frame_number)
            image = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)
            if image is None:
                await websocket.send_json({"type": "error", "detail": "Invalid image"})
                continue
            global _model
            detections = []
            try:
                if _model is None:
                    from ultralytics import YOLO
                    _model = YOLO(str(settings.detect_model))
                result = _model.predict(source=image, imgsz=settings.image_size, conf=settings.confidence_threshold, device=settings.device, verbose=False)[0]
                for box in result.boxes:
                    class_id = int(box.cls.item())
                    confidence = float(box.conf.item())
                    x1, y1, x2, y2 = [float(value) for value in box.xyxy[0].tolist()]
                    detections.append({"class_id": class_id, "class_name": DEFAULT_CLASS_NAMES[class_id] if class_id < len(DEFAULT_CLASS_NAMES) else str(class_id), "confidence": confidence, "x1": x1, "y1": y1, "x2": x2, "y2": y2})
            except Exception as exc:
                await websocket.send_json({"type": "error", "detail": f"Inference failed: {exc}"})
            location = gps or get_server_location()
            store.update_session(session_id, total_detections=session["total_detections"] + len(detections), gps_track=store.get_session(session_id)["gps_track"] + [location])
            saved_frame = None
            if detections:
                output_dir = FRAMES_DIR / "camera" / session_id
                output_dir.mkdir(parents=True, exist_ok=True)
                image_path = output_dir / f"frame_{frame_number:06d}.jpg"
                # Preserve the captured source; the shared image endpoint
                # renders these detections as an overlay for every live frame.
                image_path.write_bytes(payload)
                saved_frame = store.save_camera_frame(session_id, str(image_path), frame_number, detections, location)
            # `saved_frame` contains `created_at`, which is a datetime.  Unlike
            # normal FastAPI responses, WebSocket.send_json does not run values
            # through FastAPI's JSON encoder before calling json.dumps.
            await websocket.send_json(jsonable_encoder({
                "type": "frame_result",
                "session_id": session_id,
                "frame_number": frame_number,
                "detections": detections,
                "gps": location,
                "saved_frame": saved_frame,
            }))
    except WebSocketDisconnect:
        pass
    finally:
        try:
            store.update_session(session_id, active=False, ended_at=datetime.now(timezone.utc))
        except KeyError:
            pass
