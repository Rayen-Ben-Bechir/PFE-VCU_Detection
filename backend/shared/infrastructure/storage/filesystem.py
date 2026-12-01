"""
File storage helpers — save uploaded videos, save filtered frames.
"""
import cv2
import shutil
from pathlib import Path
from datetime import datetime
from backend.config import UPLOAD_DIR, FRAMES_DB_DIR
from backend.models import DetectionNormalized


def save_uploaded_video(file_bytes: bytes, filename: str) -> Path:
    """Save an uploaded video file to the uploads directory."""
    # Sanitize filename
    safe_name = Path(filename).name
    dest = UPLOAD_DIR / safe_name
    # Avoid overwriting
    counter = 1
    while dest.exists():
        stem = dest.stem
        suffix = dest.suffix
        dest = UPLOAD_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    dest.write_bytes(file_bytes)
    return dest


def get_video_info(video_path: str) -> tuple[float, int]:
    """Get (fps, total_frame_count) from a video file."""
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return fps, total


def save_uploaded_gpx(file_bytes: bytes, filename: str) -> Path:
    """Save an uploaded GPX file to the uploads directory."""
    safe_name = Path(filename).name
    dest = UPLOAD_DIR / safe_name
    counter = 1
    while dest.exists():
        stem = dest.stem
        suffix = dest.suffix
        dest = UPLOAD_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    dest.write_bytes(file_bytes)
    return dest


def save_filtered_frame(frame: cv2.typing.MatLike, video_id: str, frame_number: int) -> Path:
    """
    Save a filtered frame as JPEG to the frames_db directory.
    Returns the path to the saved image.
    """
    # Organize by video_id subfolder
    subdir = FRAMES_DB_DIR / video_id
    subdir.mkdir(parents=True, exist_ok=True)
    dest = subdir / f"frame_{frame_number:06d}.jpg"
    cv2.imwrite(str(dest), frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return dest


def delete_video_files(video_path: str):
    """Delete a video file from disk."""
    p = Path(video_path)
    if p.exists():
        p.unlink()


def delete_frame_folder(video_id: str):
    """Delete all saved frames for a given video_id."""
    subdir = FRAMES_DB_DIR / video_id
    if subdir.exists():
        shutil.rmtree(subdir)


def save_label_file(video_id: str, frame_number: int, detections: list[DetectionNormalized]) -> Path:
    """Save YOLO-format label file (.txt) for a frame.

    Each line: class_id center_x center_y width height (normalized 0-1).
    """
    subdir = FRAMES_DB_DIR / video_id / "labels"
    subdir.mkdir(parents=True, exist_ok=True)
    dest = subdir / f"frame_{frame_number:06d}.txt"
    with open(dest, "w") as f:
        for d in detections:
            f.write(f"{d.class_id} {d.center_x} {d.center_y} {d.width} {d.height}\n")
    return dest