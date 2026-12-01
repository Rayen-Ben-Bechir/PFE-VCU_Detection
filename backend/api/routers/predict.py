"""Prediction-query HTTP adapter."""
from fastapi import APIRouter, Depends, HTTPException

from backend.models import AuthenticatedUser, VideoOut
from backend.modules.detection.application.prediction_queries import PredictionQueryService
from backend.modules.detection.infrastructure.mongo_queries import MongoPredictionReadRepository
from backend.modules.identity.infrastructure.jwt import get_current_user, is_doc_owned_by_user
from backend.shared.domain.errors import NotFoundError

router = APIRouter(prefix="/api/predict", tags=["Predict"])


def get_prediction_queries() -> PredictionQueryService:
    return PredictionQueryService(MongoPredictionReadRepository())


@router.get("/status/{video_id}", response_model=VideoOut)
async def get_prediction_status(video_id: str, current_user: AuthenticatedUser = Depends(get_current_user), service: PredictionQueryService = Depends(get_prediction_queries)):
    try:
        video = service.status(video_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    if not is_doc_owned_by_user(video, current_user):
        raise HTTPException(403, "You do not have access to this video")
    return VideoOut(**video)


@router.get("/{video_id}/summary")
async def get_prediction_summary(video_id: str, current_user: AuthenticatedUser = Depends(get_current_user), service: PredictionQueryService = Depends(get_prediction_queries)):
    try:
        result = service.summary(video_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    video = result["video"]
    if not is_doc_owned_by_user(video, current_user):
        raise HTTPException(403, "You do not have access to this video")
    summary = result["summary"]
    return {"video_id": video_id, "filename": video["filename"], "status": video["status"], "fps": video.get("fps"), "total_video_frames": video.get("frame_count"), **summary}
