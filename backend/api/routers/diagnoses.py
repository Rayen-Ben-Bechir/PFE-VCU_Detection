from fastapi import APIRouter, Depends, HTTPException

from ...models import DiagnosisOut, FrameOut
from ...store import store
from ...services.diagnosis import diagnose
from ...services.auth import User, current_user, is_admin


def _authorized_frame(frame_id: str, user: User):
    try:
        frame = store.get_frame(frame_id)
        video = store.get_video(frame.video_id)
        if not is_admin(user) and video.user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Frame not found")
        return frame
    except KeyError as exc:
        # Live-camera detections live in `camera_frames`, rather than the
        # uploaded-video `frames` collection. Adapt them to FrameOut so the
        # shared diagnosis service can process both sources identically.
        try:
            camera_frame = store.get_camera_frame(frame_id)
            session = store.get_session(camera_frame["session_id"])
            if not is_admin(user) and session.get("user_id") not in (None, user.user_id):
                raise HTTPException(status_code=404, detail="Frame not found")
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

router = APIRouter(prefix="/api/frames", tags=["diagnosis"])


@router.get("/{frame_id}/diagnosis", response_model=DiagnosisOut)
def get_diagnosis(frame_id: str, user: User = Depends(current_user)) -> DiagnosisOut:
    frame = _authorized_frame(frame_id, user)
    return diagnose(frame)


@router.post("/{frame_id}/diagnosis", response_model=DiagnosisOut)
def create_diagnosis(frame_id: str, force: bool = False, user: User = Depends(current_user)) -> DiagnosisOut:
    frame = _authorized_frame(frame_id, user)
    return diagnose(frame, force=force)
