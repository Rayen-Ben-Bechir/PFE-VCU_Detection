"""Filesystem storage adapters shared by feature modules."""
from .filesystem import (
    delete_frame_folder,
    delete_video_files,
    get_video_info,
    save_filtered_frame,
    save_label_file,
    save_uploaded_gpx,
    save_uploaded_video,
)

__all__ = [
    "delete_frame_folder", "delete_video_files", "get_video_info", "save_filtered_frame",
    "save_label_file", "save_uploaded_gpx", "save_uploaded_video",
]
