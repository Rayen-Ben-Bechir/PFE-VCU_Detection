"""HTTP and WebSocket transport adapter for live-camera use cases."""
import base64
import json
import time

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect

from backend.models import AuthenticatedUser, LiveSessionOut
from backend.modules.camera.application.service import CameraService
from backend.modules.camera.infrastructure.adapters import MongoCameraRepository, OpenCvLiveFrameProcessor, SystemLocationProvider
from backend.modules.identity.infrastructure.jwt import get_current_user, get_websocket_user, is_doc_owned_by_user
from backend.shared.domain.errors import NotFoundError

router = APIRouter(prefix="/api/camera", tags=["Camera"])
MIN_FRAME_INTERVAL = 0.2
_service = CameraService(MongoCameraRepository(), OpenCvLiveFrameProcessor(), SystemLocationProvider())


def get_camera_service() -> CameraService:
    return _service


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    try:
        user = get_websocket_user(websocket)
    except HTTPException:
        await websocket.close(code=4401); return
    requested_protocols = [item.strip() for item in websocket.headers.get("sec-websocket-protocol", "").split(",")]
    await websocket.accept(subprotocol="jwt" if requested_protocols and requested_protocols[0].lower() == "jwt" else None)
    service = get_camera_service(); session = service.start(user); last_processed = 0.0
    try:
        while True:
            raw = await websocket.receive()
            if raw["type"] == "websocket.disconnect": break
            image_bytes = None; client_gps = None
            if raw.get("bytes"): image_bytes = raw["bytes"]
            elif raw.get("text"):
                payload = json.loads(raw["text"])
                if payload.get("command") == "stop": break
                if "image" not in payload:
                    await websocket.send_json({"error": "No image data found in message"}); continue
                image_bytes = base64.b64decode(payload["image"]); client_gps = payload.get("gps") if isinstance(payload.get("gps"), dict) else None
            if not image_bytes: continue
            now = time.monotonic()
            if now - last_processed < MIN_FRAME_INTERVAL: continue
            last_processed = now
            try:
                await websocket.send_json(await service.process_frame(session, image_bytes, client_gps))
            except ValueError as exc:
                await websocket.send_json({"error": str(exc)})
            except Exception:
                await websocket.send_json({"error": "Unable to process camera frame"})
    except WebSocketDisconnect:
        pass
    finally:
        service.stop(session.session_id)


@router.get("/status")
async def status(current_user: AuthenticatedUser = Depends(get_current_user), service: CameraService = Depends(get_camera_service)):
    active = [{"session_id": item.session_id, "start_time": item.started_at.isoformat(), "frame_count": item.frame_count, "detection_count": item.detection_count} for item in service.active.values() if item.active and (current_user.is_admin or item.user.user_id == current_user.user_id)]
    return {"active_sessions_count": len(active), "active_sessions": active}


@router.get("/sessions")
async def list_sessions(current_user: AuthenticatedUser = Depends(get_current_user), service: CameraService = Depends(get_camera_service)):
    return [LiveSessionOut(**item).model_dump(mode="json") for item in service.list_sessions(current_user)]


@router.get("/sessions/{session_id}")
async def get_session(session_id: str, current_user: AuthenticatedUser = Depends(get_current_user), service: CameraService = Depends(get_camera_service)):
    try: item = service.session(session_id)
    except NotFoundError as exc: raise HTTPException(404, str(exc)) from exc
    if not is_doc_owned_by_user(item, current_user): raise HTTPException(403, "You do not have access to this session")
    return LiveSessionOut(**item).model_dump(mode="json")


@router.get("/sessions/{session_id}/frames")
async def session_frames(session_id: str, skip: int = 0, limit: int = 100, current_user: AuthenticatedUser = Depends(get_current_user), service: CameraService = Depends(get_camera_service)):
    try: session = service.session(session_id)
    except NotFoundError as exc: raise HTTPException(404, str(exc)) from exc
    if not is_doc_owned_by_user(session, current_user): raise HTTPException(403, "You do not have access to this session")
    return [{"id": str(item["_id"]), "frame_number": item["frame_number"], "image_path": item["image_path"], "gps": item.get("gps"), "detections": item.get("detections", []), "created_at": item.get("created_at")} for item in service.frames(session_id, skip=skip, limit=limit)]


@router.post("/sessions/{session_id}/stop")
async def stop_session(session_id: str, current_user: AuthenticatedUser = Depends(get_current_user), service: CameraService = Depends(get_camera_service)):
    state = service.active.get(session_id)
    if not state or not state.active: raise HTTPException(404, "Session not found or already stopped")
    if not current_user.is_admin and state.user.user_id != current_user.user_id: raise HTTPException(403, "You do not have access to this session")
    service.stop(session_id)
    return {"message": "Session stopped", "session_id": session_id}
