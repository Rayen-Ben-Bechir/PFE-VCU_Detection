"""FastAPI transport adapter for the frames module."""
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from backend.models import AuthenticatedUser, FrameListItem, FrameOut
from backend.modules.frames.application.service import FrameService
from backend.modules.frames.infrastructure import LocalFrameImageStore, MongoFrameRepository
from backend.modules.identity.infrastructure.jwt import get_current_user, is_doc_owned_by_user
from backend.shared.domain.errors import AccessDeniedError, NotFoundError

router = APIRouter(prefix="/api/frames", tags=["Frames"])


def get_frame_service() -> FrameService:
    return FrameService(MongoFrameRepository(), LocalFrameImageStore())


@router.get("", response_model=list[FrameListItem])
async def list_frames(
    video_id: str | None = Query(None),
    session_id: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: FrameService = Depends(get_frame_service),
):
    query: dict = {}
    if video_id:
        query["video_id"] = video_id
    if session_id:
        query["session_id"] = session_id
    if not current_user.is_admin:
        query["user_id"] = current_user.user_id
    return [FrameListItem(**frame) for frame in service.list(query, skip=skip, limit=limit)]


@router.get("/{frame_id}", response_model=FrameOut)
async def get_frame(
    frame_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: FrameService = Depends(get_frame_service),
):
    try:
        frame = service.get(frame_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")
    return FrameOut(**frame)


@router.get("/{frame_id}/image")
async def get_frame_image(
    frame_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    service: FrameService = Depends(get_frame_service),
):
    try:
        frame = service.get(frame_id)
        path = service.image_path(frame)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except AccessDeniedError as exc:
        raise HTTPException(403, str(exc)) from exc
    if not is_doc_owned_by_user(frame, user):
        raise HTTPException(403, "You do not have access to this frame")
    return FileResponse(str(path), media_type="image/jpeg", filename=path.name)
