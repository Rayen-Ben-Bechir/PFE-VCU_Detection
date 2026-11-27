"""
Frame filtering service — reuses logic from keep_detected_frames.py.
Filters out frames where detections are in sky/trees/edges, keeps only
frames with 1-3 valid road-area detections.
"""
from pathlib import Path
from backend.config import ROAD_THRESHOLD, SIDE_MARGIN, TOP_MARGIN, MAX_VALID_DETECTIONS
from backend.models import Detection, DetectionNormalized


def is_in_valid_area(
    center_y: float,
    center_x: float,
    road_threshold: float = ROAD_THRESHOLD,
    side_margin: float = SIDE_MARGIN,
    top_margin: float = TOP_MARGIN,
) -> bool:
    """
    Check if a detection is in the road area (not sky/trees/edges).
    - center_y > road_threshold: lower portion of image (road)
    - center_x between side_margin and (1-side_margin): not far edges
    - center_y > top_margin: not sky/trees
    """
    return (
        center_y > road_threshold
        and side_margin < center_x < (1 - side_margin)
        and center_y > top_margin
    )


def count_valid_detections(detections: list[Detection], img_w: int, img_h: int) -> int:
    """
    Count how many detections fall in the valid road area.
    Converts absolute xyxy to normalized center coordinates.
    """
    valid = 0
    for d in detections:
        cx = (d.x1 + d.x2) / 2 / img_w
        cy = (d.y1 + d.y2) / 2 / img_h
        if is_in_valid_area(cy, cx):
            valid += 1
    return valid


def filter_detections_by_area(
    detections: list[Detection], img_w: int, img_h: int
) -> list[Detection]:
    """Return only detections that are in the valid road area."""
    valid = []
    for d in detections:
        cx = (d.x1 + d.x2) / 2 / img_w
        cy = (d.y1 + d.y2) / 2 / img_h
        if is_in_valid_area(cy, cx):
            valid.append(d)
    return valid


def should_keep_frame(
    detections: list[Detection], img_w: int, img_h: int
) -> bool:
    """
    Determine if a frame should be kept:
    - Must have at least 1 valid detection
    - Must have at most MAX_VALID_DETECTIONS valid detections
    """
    valid_count = count_valid_detections(detections, img_w, img_h)
    return 1 <= valid_count <= MAX_VALID_DETECTIONS


def normalize_detection(d: Detection, img_w: int, img_h: int) -> DetectionNormalized:
    """Convert absolute xyxy detection to normalized YOLO format."""
    return DetectionNormalized(
        class_id=d.class_id,
        center_x=round((d.x1 + d.x2) / 2 / img_w, 6),
        center_y=round((d.y1 + d.y2) / 2 / img_h, 6),
        width=round((d.x2 - d.x1) / img_w, 6),
        height=round((d.y2 - d.y1) / img_h, 6),
    )