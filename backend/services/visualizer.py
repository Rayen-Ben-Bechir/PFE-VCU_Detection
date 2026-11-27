"""
Frame visualization service — draws colored bounding boxes, class labels,
and confidence scores on frames, matching the output of ultralytics'
save=True + save_frames=True.
"""
import cv2
import numpy as np
from backend.config import CLASS_NAMES
from backend.models import Detection

# Colors for each class in BGR format (OpenCV uses BGR)
CLASS_COLORS = {
    0: (0, 0, 255),     # pothole -> Red
    1: (0, 255, 0),     # crack   -> Green
    2: (255, 0, 0),     # manhole -> Blue
}

# Fallback color for unknown classes
_DEFAULT_COLOR = (255, 255, 255)  # White


def get_color(class_id: int) -> tuple[int, int, int]:
    """Get the BGR color for a given class ID."""
    return CLASS_COLORS.get(class_id, _DEFAULT_COLOR)


def draw_detections(frame: np.ndarray, detections: list[Detection]) -> np.ndarray:
    """
    Draw bounding boxes, class labels, and confidence scores on a frame.

    For each detection:
      - Draws a colored rectangle around the detected object
      - Draws a filled label bar above the rectangle
      - Writes the class name and confidence score on the label bar

    Args:
        frame: The original image (numpy array, BGR from OpenCV).
        detections: List of Detection objects to draw.

    Returns:
        A new annotated frame (the original is not modified).
    """
    annotated = frame.copy()

    for d in detections:
        color = get_color(d.class_id)
        x1, y1, x2, y2 = int(d.x1), int(d.y1), int(d.x2), int(d.y2)

        # --- Draw bounding box rectangle ---
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness=2)

        # --- Prepare label text ---
        label = f"{d.class_name} {d.confidence:.2f}"

        # Measure text size to draw background
        (label_w, label_h), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
        )

        # --- Draw filled label background above the box ---
        label_y1 = max(y1 - label_h - 4, 0)  # clamp to top of image
        cv2.rectangle(
            annotated,
            (x1, label_y1),
            (x1 + label_w + 4, y1),
            color,
            thickness=-1,  # filled
        )

        # --- Draw label text in white ---
        cv2.putText(
            annotated,
            label,
            (x1 + 2, y1 - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    return annotated