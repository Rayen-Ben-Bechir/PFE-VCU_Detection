from __future__ import annotations

import cv2
import numpy as np


def annotate_detections(image: np.ndarray, detections: list[dict]) -> np.ndarray:
    """Return a display-ready image with detection boxes and labels."""
    annotated = image.copy()
    for detection in detections:
        x1, y1, x2, y2 = (round(detection[key]) for key in ("x1", "y1", "x2", "y2"))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 200, 0), 2)
        label = f'{detection["class_name"]} {detection["confidence"]:.0%}'
        label_y = max(18, y1 - 6)
        (label_width, label_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(annotated, (x1, label_y - label_height - 5), (x1 + label_width + 4, label_y + 3), (0, 200, 0), -1)
        cv2.putText(annotated, label, (x1 + 2, label_y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    return annotated
