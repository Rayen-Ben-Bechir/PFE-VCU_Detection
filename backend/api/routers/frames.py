from __future__ import annotations

from pathlib import Path

import cv2
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response

from ...store import store
from ...services.auth import User, current_user, is_admin
from ...services.annotation import annotate_detections
from ...models import FrameListItem, FrameOut


router = APIRouter(prefix="/api/frames", tags=["frames"])


@router.get("", response_model=list[FrameListItem])
def list_frames(video_id: str | None = None, user: User = Depends(current_user)) -> list[FrameListItem]:
    frames = store.list_frames(video_id)
    if is_admin(user):
        return frames
    allowed = {video.video_id for video in store.list_videos() if video.user_id in (None, user.user_id)}
    return [frame for frame in frames if frame.video_id in allowed]


@router.get("/{frame_id}", response_model=FrameOut)
def get_frame(frame_id: str, user: User = Depends(current_user)) -> FrameOut:
    try:
        frame = store.get_frame(frame_id)
        if not is_admin(user) and store.get_video(frame.video_id).user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Frame not found")
        return frame
    except KeyError as exc:
        try:
            camera_frame = store.get_camera_frame(frame_id)
            session = store.get_session(camera_frame["session_id"])
            if not is_admin(user) and session.get("user_id") not in (None, user.user_id):
                raise HTTPException(status_code=404, detail="Frame not found")
            # Present live-camera records in the same shape the detail screen
            # already expects for uploaded-video frames.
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
        except KeyError:
            raise HTTPException(status_code=404, detail="Frame not found") from exc


@router.get("/{frame_id}/image")
def get_frame_image(frame_id: str, user: User = Depends(current_user)):
    camera_detections = None
    try:
        frame = store.get_frame(frame_id)
        if not is_admin(user) and store.get_video(frame.video_id).user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Frame not found")
        image_path = Path(frame.annotated_image_path)
    except KeyError as exc:
        # Live-camera detections are stored separately from processed video
        # frames, but the frontend uses this shared image URL for both.
        try:
            frame = store.get_camera_frame(frame_id)
            session = store.get_session(frame["session_id"])
            if not is_admin(user) and session.get("user_id") not in (None, user.user_id):
                raise HTTPException(status_code=404, detail="Frame not found")
            image_path = Path(frame["image_path"])
            camera_detections = frame.get("detections", [])
        except KeyError:
            raise HTTPException(status_code=404, detail="Frame not found") from exc

    if not image_path.exists():
        raise HTTPException(status_code=404, detail="Frame image not found")
    if camera_detections is not None:
        image = cv2.imread(str(image_path))
        if image is None:
            raise HTTPException(status_code=404, detail="Frame image not found")
        success, encoded_image = cv2.imencode(".jpg", annotate_detections(image, camera_detections))
        if not success:
            raise HTTPException(status_code=500, detail="Could not render frame image")
        return Response(content=encoded_image.tobytes(), media_type="image/jpeg")
    return FileResponse(image_path)

