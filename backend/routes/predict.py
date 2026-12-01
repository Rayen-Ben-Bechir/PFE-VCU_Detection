"""
Prediction management routes — start/stop/status for video processing.
"""
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from backend.shared.infrastructure.database import frames_collection, validate_object_id, videos_collection
from backend.models import VideoOut
from backend.modules.identity.infrastructure.jwt import AuthenticatedUser, get_current_user, is_doc_owned_by_user

router = APIRouter(prefix="/api/predict", tags=["Predict"])


@router.get("/status/{video_id}", response_model=VideoOut)
async def get_prediction_status(video_id: str, current_user: AuthenticatedUser = Depends(get_current_user)):
    """Get the current processing status of a video."""
    doc = videos_collection().find_one({"_id": validate_object_id(video_id, "video_id")})
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")
    return VideoOut(**doc)


@router.get("/{video_id}/summary")
async def get_prediction_summary(video_id: str, current_user: AuthenticatedUser = Depends(get_current_user)):
    """Get a summary of predictions for a processed video."""
    video = videos_collection().find_one({"_id": validate_object_id(video_id, "video_id")})
    if not video:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(video, current_user):
        raise HTTPException(403, "You do not have access to this video")

    # Aggregate frame stats
    pipeline = [
        {"$match": {"video_id": video_id}},
        {
            "$group": {
                "_id": None,
                "total_frames": {"$sum": 1},
                "total_detections": {"$sum": {"$size": {"$ifNull": ["$detections", []]}}},
            }
        },
    ]
    result = list(frames_collection().aggregate(pipeline))
    stats = result[0] if result else {"total_frames": 0, "total_detections": 0}

    # Count by class
    class_pipeline = [
        {"$match": {"video_id": video_id}},
        {"$unwind": "$detections"},
        {
            "$group": {
                "_id": "$detections.class_name",
                "count": {"$sum": 1},
            }
        },
    ]
    class_counts = {
        item["_id"]: item["count"]
        for item in frames_collection().aggregate(class_pipeline)
    }

    return {
        "video_id": video_id,
        "filename": video["filename"],
        "status": video["status"],
        "fps": video.get("fps"),
        "total_video_frames": video.get("frame_count"),
        "frames_saved": stats["total_frames"],
        "total_detections": stats["total_detections"],
        "detections_by_class": class_counts,
    }
