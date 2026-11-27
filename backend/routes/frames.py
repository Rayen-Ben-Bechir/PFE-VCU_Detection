"""
Frame listing and detail routes.
"""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Header
from fastapi.responses import FileResponse

from backend.database import frames_collection, validate_object_id
from backend.config import FRAMES_DB_DIR
from backend.models import FrameListItem, FrameOut
from backend.services.auth import AuthenticatedUser, get_current_user, get_user_from_token, is_doc_owned_by_user

router = APIRouter(prefix="/api/frames", tags=["Frames"])


@router.get("", response_model=list[FrameListItem])
async def list_frames(
    video_id: str | None = Query(None, description="Optional video filter"),
    session_id: str | None = Query(None, description="Optional live session filter"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """List frames visible to the current user."""
    query: dict = {}
    if video_id:
        query["video_id"] = video_id
    if session_id:
        query["session_id"] = session_id
    if not current_user.is_admin:
        query["user_id"] = current_user.user_id

    docs = (
        frames_collection()
        .find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )
    return [FrameListItem(**doc) for doc in docs]


@router.get("/{frame_id}", response_model=FrameOut)
async def get_frame(
    frame_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Return a single frame if the caller owns it or is an admin."""
    doc = frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})
    if not doc:
        raise HTTPException(status_code=404, detail="Frame not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(status_code=403, detail="You do not have access to this frame")
    return FrameOut(**doc)


@router.get("/{frame_id}/image")
async def get_frame_image(
    frame_id: str,
    token: str | None = Query(None, description="JWT access token for browser image requests"),
    authorization: str | None = Header(default=None, alias="Authorization"),
):
    """Serve the saved frame image for a single frame."""
    current_user: AuthenticatedUser | None = None
    bearer = authorization or ""
    if bearer.lower().startswith("bearer "):
        try:
            current_user = get_user_from_token(bearer.split(" ", 1)[1].strip())
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc
    elif token:
        try:
            current_user = get_user_from_token(token)
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc
    else:
        raise HTTPException(status_code=401, detail="Authentication required")

    doc = frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})
    if not doc:
        raise HTTPException(status_code=404, detail="Frame not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(status_code=403, detail="You do not have access to this frame")

    image_path = doc.get("image_path")
    if not image_path:
        raise HTTPException(status_code=404, detail="Frame image not available")

    path = Path(image_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Frame image file not found")

    # Only serve images that live under the configured frames directory.
    try:
        path.resolve().relative_to(FRAMES_DB_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Invalid frame image path") from exc

    return FileResponse(str(path), media_type="image/jpeg", filename=path.name)
