"""
Video upload & management routes.
"""
import asyncio
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from backend.database import frames_collection, validate_object_id, videos_collection
from backend.models import VideoListItem, VideoOut
from backend.services.auth import (
    AuthenticatedUser,
    apply_owner_filter,
    get_current_user,
    is_doc_owned_by_user,
    owner_fields,
)
from backend.services.filter import filter_detections_by_area, normalize_detection, should_keep_frame
from backend.services.gps import get_location
from backend.services.gpx import get_gps_for_frame, parse_gpx_points
from backend.services.predictor import predict_video_stream
from backend.services.storage import (
    delete_frame_folder,
    delete_video_files,
    get_video_info,
    save_filtered_frame,
    save_label_file,
    save_uploaded_gpx,
    save_uploaded_video,
)
from backend.services.visualizer import draw_detections

router = APIRouter(prefix="/api/videos", tags=["Videos"])


@router.post("/upload", response_model=VideoOut)
async def upload_video(
    file: UploadFile = File(...),
    gpx_file: UploadFile | None = File(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Upload a video file and an optional GPX track for GPS enrichment."""
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    if gpx_file is not None and gpx_file.filename and not gpx_file.filename.lower().endswith(".gpx"):
        raise HTTPException(400, "GPX file must have a .gpx extension")

    file_bytes = await file.read()
    saved_path = save_uploaded_video(file_bytes, file.filename)

    gpx_path = None
    if gpx_file is not None and gpx_file.filename:
        gpx_bytes = await gpx_file.read()
        gpx_path = save_uploaded_gpx(gpx_bytes, gpx_file.filename)

    fps, frame_count = get_video_info(str(saved_path))

    gps = await get_location()
    doc = {
        "filename": file.filename,
        "filepath": str(saved_path),
        "status": "uploaded",
        "fps": fps,
        "frame_count": frame_count,
        "gps": gps.model_dump(),
        "gpx_path": str(gpx_path) if gpx_path else None,
        "gps_source": "gpx" if gpx_path else "server_fallback",
        "error_message": None,
        "created_at": datetime.now(timezone.utc),
        **owner_fields(current_user),
    }
    result = videos_collection().insert_one(doc)
    doc["_id"] = result.inserted_id

    return VideoOut(**doc)


@router.get("", response_model=list[VideoListItem])
async def list_videos(
    skip: int = 0,
    limit: int = 20,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """List uploaded videos for the current user, newest first."""
    query = apply_owner_filter({}, current_user)
    cursor = videos_collection().find(query).sort("created_at", -1).skip(skip).limit(limit)
    return [VideoListItem(**doc) for doc in cursor]


@router.get("/{video_id}", response_model=VideoOut)
async def get_video(
    video_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Get details of a single video."""
    doc = videos_collection().find_one({"_id": validate_object_id(video_id, "video_id")})
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")
    return VideoOut(**doc)


@router.delete("/{video_id}")
async def delete_video(
    video_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Delete a video and all its associated frames."""
    oid = validate_object_id(video_id, "video_id")
    doc = videos_collection().find_one({"_id": oid})
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")

    delete_video_files(doc["filepath"])
    delete_frame_folder(video_id)

    frames_collection().delete_many({"video_id": video_id})
    videos_collection().delete_one({"_id": oid})

    return {"message": "Video deleted successfully"}


@router.post("/{video_id}/process")
async def process_video(
    video_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """
    Start processing a video: run YOLO inference, filter frames, save to DB.
    Runs as a background task.
    """
    oid = validate_object_id(video_id, "video_id")
    doc = videos_collection().find_one({"_id": oid})
    if not doc:
        raise HTTPException(404, "Video not found")
    if not is_doc_owned_by_user(doc, current_user):
        raise HTTPException(403, "You do not have access to this video")

    videos_collection().update_one(
        {"_id": oid},
        {"$set": {"status": "processing"}},
    )

    asyncio.create_task(_process_video_task(video_id, doc["filepath"], doc))

    return {"message": "Processing started", "video_id": video_id}


async def _process_video_task(video_id: str, video_path: str, video_doc: dict):
    """Background task: run inference, filter, save frames & detections."""
    try:
        oid = validate_object_id(video_id, "video_id")
        doc = videos_collection().find_one({"_id": oid})
        if not doc:
            raise RuntimeError("Video not found")

        gpx_points = None
        if doc.get("gpx_path"):
            try:
                gpx_points = parse_gpx_points(Path(doc["gpx_path"]))
            except Exception as exc:
                print(f"[GPX] Could not parse {doc['gpx_path']}: {exc}")

        saved_count = 0
        for frame_idx, frame, detections, fps, total_frames in predict_video_stream(video_path):
            h, w = frame.shape[:2]

            if not should_keep_frame(detections, w, h):
                continue

            valid_dets = filter_detections_by_area(detections, w, h)
            annotated_frame = draw_detections(frame, valid_dets)
            img_path = save_filtered_frame(annotated_frame, video_id, frame_idx)

            norm_dets = [normalize_detection(d, w, h) for d in valid_dets]
            save_label_file(video_id, frame_idx, norm_dets)

            if gpx_points:
                gpx_start_time = next((pt.timestamp for pt in gpx_points if pt.timestamp is not None), None)
                gps = get_gps_for_frame(
                    gpx_points,
                    frame_number=frame_idx,
                    total_frames=total_frames or 1,
                    fps=fps or 1.0,
                    start_time=gpx_start_time,
                )
            else:
                gps = await get_location()

            frame_doc = {
                "video_id": video_id,
                "frame_number": frame_idx,
                "image_path": str(img_path),
                "gps": gps.model_dump(),
                "detections": [d.model_dump() for d in valid_dets],
                "created_at": datetime.now(timezone.utc),
                "session_id": None,
                **owner_fields(
                    AuthenticatedUser(
                        user_id=video_doc.get("user_id"),
                        name=video_doc.get("user_name"),
                        email=video_doc.get("user_email"),
                        role=video_doc.get("user_role"),
                    )
                ),
            }
            frames_collection().insert_one(frame_doc)
            saved_count += 1

        oid = validate_object_id(video_id, "video_id")
        videos_collection().update_one(
            {"_id": oid},
            {"$set": {"status": "done"}},
        )
        print(f"[Process] Video {video_id}: saved {saved_count} frames")

    except Exception as e:
        print(f"[Process] Error processing video {video_id}: {e}")
        oid = validate_object_id(video_id, "video_id")
        videos_collection().update_one(
            {"_id": oid},
            {"$set": {"status": "error", "error_message": str(e)}},
        )
