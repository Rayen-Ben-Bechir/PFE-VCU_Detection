"""
Video upload & management routes.
"""
import asyncio

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from backend.api.dependencies import get_video_application_service
from backend.models import VideoListItem, VideoOut
from backend.modules.videos.application.service import VideoApplicationService
from backend.modules.videos.domain.commands import UploadVideoCommand
from backend.modules.identity.infrastructure.jwt import (
    AuthenticatedUser,
    apply_owner_filter,
    get_current_user,
    is_doc_owned_by_user,
)

router = APIRouter(prefix="/api/videos", tags=["Videos"])


@router.post("/upload", response_model=VideoOut)
async def upload_video(
    file: UploadFile = File(...),
    gpx_file: UploadFile | None = File(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VideoApplicationService = Depends(get_video_application_service),
):
    """Upload a video file and an optional GPX track for GPS enrichment."""
    try:
        document = await service.upload(UploadVideoCommand(
            filename=file.filename or "",
            content=await file.read(),
            user=current_user,
            gpx_filename=gpx_file.filename if gpx_file else None,
            gpx_content=await gpx_file.read() if gpx_file and gpx_file.filename else None,
        ))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return VideoOut(**document)


@router.get("", response_model=list[VideoListItem])
async def list_videos(
    skip: int = 0,
    limit: int = 20,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VideoApplicationService = Depends(get_video_application_service),
):
    """List uploaded videos for the current user, newest first."""
    query = apply_owner_filter({}, current_user)
    return [VideoListItem(**doc) for doc in service.list_for(query, skip=skip, limit=limit)]


@router.get("/{video_id}", response_model=VideoOut)
async def get_video(
    video_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VideoApplicationService = Depends(get_video_application_service),
):
    """Get details of a single video."""
    doc = service.get(video_id)
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")
    return VideoOut(**doc)


@router.delete("/{video_id}")
async def delete_video(
    video_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VideoApplicationService = Depends(get_video_application_service),
):
    """Delete a video and all its associated frames."""
    doc = service.get(video_id)
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")

    service.delete(video_id)

    return {"message": "Video deleted successfully"}


@router.post("/{video_id}/process")
async def process_video(
    video_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VideoApplicationService = Depends(get_video_application_service),
):
    """
    Start processing a video: run YOLO inference, filter frames, save to DB.
    Runs as a background task.
    """
    doc = service.get(video_id)
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")

    service.start_processing(video_id)

    asyncio.create_task(_process_video_task(video_id, doc, service))

    return {"message": "Processing started", "video_id": video_id}


async def _process_video_task(
    video_id: str, video_doc: dict, service: VideoApplicationService
) -> None:
    """Temporary in-process task; the use case is ready for a durable worker."""
    try:
        saved_count = await service.process(video_id, video_doc)
        print(f"[Process] Video {video_id}: saved {saved_count} frames")
    except Exception as exc:
        print(f"[Process] Error processing video {video_id}: {exc}")
