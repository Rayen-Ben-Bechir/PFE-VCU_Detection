from fastapi import APIRouter, HTTPException

from ...models import PredictionStatusOut, ProcessSummary
from ...store import store

router = APIRouter(prefix="/api/predict", tags=["prediction"])


@router.get("/status/{video_id}", response_model=PredictionStatusOut)
def prediction_status(video_id: str) -> PredictionStatusOut:
    try:
        video = store.get_video(video_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Video not found") from exc
    summary = store.get_summary(video_id)
    return PredictionStatusOut(video_id=video_id, status=video.status, frames_seen=summary.get("frames_seen", 0), frames_kept=summary.get("frames_kept", video.frame_count), detections_found=summary.get("detections_found", 0), error_message=video.error_message)


@router.get("/{video_id}/summary", response_model=ProcessSummary)
def prediction_summary(video_id: str) -> ProcessSummary:
    try:
        video = store.get_video(video_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Video not found") from exc
    summary = store.get_summary(video_id)
    return ProcessSummary(video_id=video_id, frames_seen=summary.get("frames_seen", 0), frames_kept=summary.get("frames_kept", video.frame_count), detections_found=summary.get("detections_found", 0), output_dir=str(video.filepath), status=video.status if video.status in {"queued", "processing", "done", "error"} else "error", error_message=video.error_message)
