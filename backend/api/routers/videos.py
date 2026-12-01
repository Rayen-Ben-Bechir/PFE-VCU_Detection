from __future__ import annotations

from pathlib import Path
import shutil

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from ...config import FRAMES_DIR, UPLOADS_DIR, settings
from ...models import ProcessRequest, ProcessSummary, VideoCreateResponse, VideoOut
from ...store import MemoryStore, store
from ...services.auth import User, current_user, is_admin
from ...services.pipeline import run_detection
from ...services.gpx import interpolate, parse_gpx


router = APIRouter(prefix="/api/videos", tags=["videos"])
def _save_upload(file: UploadFile) -> Path:
    allowed_extensions = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
    extension = Path(file.filename or "").suffix.lower()
    if extension not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"Unsupported video format: {extension or 'missing extension'}")
    target = UPLOADS_DIR / Path(file.filename).name
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as buffer:
        total = 0
        limit = settings.max_upload_size_mb * 1024 * 1024
        while chunk := file.file.read(1024 * 1024):
            total += len(chunk)
            if total > limit:
                target.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail=f"Video exceeds {settings.max_upload_size_mb} MB limit")
            buffer.write(chunk)
    return target


@router.post("/upload", response_model=VideoCreateResponse)
async def upload_video(file: UploadFile = File(...), user: User = Depends(current_user)) -> VideoCreateResponse:
    saved_path = _save_upload(file)
    video = store.create_video(filename=file.filename, filepath=str(saved_path), user_id=user.user_id)
    return VideoCreateResponse(**video.model_dump())


@router.get("", response_model=list[VideoOut])
def list_videos(user: User = Depends(current_user)) -> list[VideoOut]:
    videos = store.list_videos()
    return videos if is_admin(user) else [video for video in videos if video.user_id in (None, user.user_id)]


@router.get("/{video_id}", response_model=VideoOut)
def get_video(video_id: str, user: User = Depends(current_user)) -> VideoOut:
    try:
        video = store.get_video(video_id)
        if not is_admin(user) and video.user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Video not found")
        return video
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Video not found") from exc


def _process_video(video_id: str, request: ProcessRequest | None) -> None:
    try:
        video = store.get_video(video_id)
        store.update_video(video_id, status="processing")
        result = run_detection(
            video_path=Path(video.filepath),
            video_id=video_id,
            sample_every_sec=(request.sample_every_sec if request else None),
            confidence_threshold=(request.confidence_threshold if request else None),
            image_size=(request.image_size if request else None),
            device=(request.device if request else None),
        )
        gpx_points = parse_gpx(Path(video.gpx_path)) if video.gpx_path and Path(video.gpx_path).exists() else []
        for frame in result.detected_frames:
            progress = frame.frame_number / max(1, result.frames_seen - 1)
            store.create_frame(
                video_id=video_id,
                frame_number=frame.frame_number,
                image_path=str(frame.source_path),
                annotated_image_path=str(frame.annotated_path),
                detections=frame.detections,
                gps=interpolate(gpx_points, progress),
                user_id=video.user_id,
            )
        store.set_summary(video_id, {
            "frames_seen": result.frames_seen,
            "frames_kept": result.frames_kept,
            "detections_found": result.detections_found,
        })
        store.update_video(video_id, status="done", frame_count=result.frames_kept)
    except Exception as exc:  # pragma: no cover - surfaced through API state
        store.set_summary(video_id, {"error_message": str(exc)})
        store.update_video(video_id, status="error", error_message=str(exc))


@router.post("/{video_id}/process", response_model=ProcessSummary)
def process_video(video_id: str, background_tasks: BackgroundTasks, request: ProcessRequest | None = None, user: User = Depends(current_user)) -> ProcessSummary:
    try:
        video = store.get_video(video_id)
        if not is_admin(user) and video.user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Video not found")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Video not found") from exc

    background_tasks.add_task(_process_video, video_id, request)
    return ProcessSummary(
        video_id=video_id,
        frames_seen=0,
        frames_kept=0,
        detections_found=0,
        output_dir=str((FRAMES_DIR / video_id).resolve()),
        status="queued",
    )


@router.post("/{video_id}/gpx")
async def upload_gpx(video_id: str, file: UploadFile = File(...), user: User = Depends(current_user)) -> dict:
    try:
        video = store.get_video(video_id)
        if not is_admin(user) and video.user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Video not found")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Video not found") from exc
    target = UPLOADS_DIR / f"{video_id}_{Path(file.filename).name}"
    target.write_bytes(await file.read())
    points = parse_gpx(target)
    store.update_video(video_id, gpx_path=str(target), gps_source="gpx")
    return {"video_id": video_id, "gpx_path": str(target), "points": len(points)}


@router.delete("/{video_id}", status_code=204)
def delete_video(video_id: str, user: User = Depends(current_user)) -> None:
    try:
        video = store.get_video(video_id)
        if not is_admin(user) and video.user_id not in (None, user.user_id):
            raise HTTPException(status_code=404, detail="Video not found")
        store.delete_video(video_id)
        Path(video.filepath).unlink(missing_ok=True)
        shutil.rmtree(FRAMES_DIR / video_id, ignore_errors=True)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Video not found") from exc
