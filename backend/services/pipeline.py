from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

import cv2
from ultralytics import YOLO

from ..config import DEFAULT_CLASS_NAMES, FRAMES_DIR, settings
from ..models import DetectionBox


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass
class ProcessResult:
    frames_seen: int
    frames_kept: int
    detections_found: int
    output_dir: Path
    detected_frames: list["DetectedFrame"]


@dataclass
class DetectedFrame:
    frame_number: int
    source_path: Path
    annotated_path: Path
    label_path: Path
    detections: list[DetectionBox]


def sample_frames(video_path: Path, out_dir: Path, every_sec: float) -> list[Path]:
    if every_sec <= 0:
        raise ValueError("sample_every_sec must be greater than 0")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        cap.release()
        raise RuntimeError(f"Could not read FPS from video: {video_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    saved_frames: list[Path] = []
    frame_index = 0
    next_sample_time = 0.0
    saved_index = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        current_time = frame_index / fps
        if current_time + 1e-9 >= next_sample_time:
            frame_path = out_dir / f"frame_{saved_index:06d}_t{next_sample_time:06.2f}.jpg"
            cv2.imwrite(str(frame_path), frame)
            saved_frames.append(frame_path)
            saved_index += 1
            next_sample_time += every_sec

        frame_index += 1

    cap.release()
    return saved_frames


def parse_yolo_labels(image_path: Path, label_path: Path, class_names: list[str]) -> list[DetectionBox]:
    detections: list[DetectionBox] = []
    if not label_path.exists() or label_path.stat().st_size == 0:
        return detections

    image = cv2.imread(str(image_path))
    if image is None:
        return detections

    height, width = image.shape[:2]
    for raw_line in label_path.read_text(encoding="utf-8").splitlines():
        parts = raw_line.strip().split()
        if len(parts) < 5:
            continue
        class_id = int(float(parts[0]))
        x_center = float(parts[1]) * width
        y_center = float(parts[2]) * height
        box_width = float(parts[3]) * width
        box_height = float(parts[4]) * height
        x1 = max(0.0, x_center - box_width / 2)
        y1 = max(0.0, y_center - box_height / 2)
        x2 = min(float(width), x_center + box_width / 2)
        y2 = min(float(height), y_center + box_height / 2)
        detections.append(
            DetectionBox(
                class_id=class_id,
                class_name=class_names[class_id] if class_id < len(class_names) else str(class_id),
                confidence=float(parts[5]) if len(parts) >= 6 else 1.0,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
            )
        )
    return detections


def run_detection(
    *,
    video_path: Path,
    video_id: str,
    sample_every_sec: float | None = None,
    confidence_threshold: float | None = None,
    image_size: int | None = None,
    device: str | None = None,
) -> ProcessResult:
    sample_every_sec = settings.sample_every_sec if sample_every_sec is None else sample_every_sec
    confidence_threshold = settings.confidence_threshold if confidence_threshold is None else confidence_threshold
    image_size = settings.image_size if image_size is None else image_size
    device = settings.device if device is None else device

    sampled_dir = Path(tempfile.mkdtemp(prefix=f"{video_id}_frames_"))
    try:
        sampled_frames = sample_frames(video_path, sampled_dir, sample_every_sec)
        if not sampled_frames:
            return ProcessResult(0, 0, 0, FRAMES_DIR / video_id, [])

        model = YOLO(str(settings.detect_model))
        predict_results = model.predict(
            source=str(sampled_dir),
            imgsz=image_size,
            conf=confidence_threshold,
            device=device,
            save=True,
            save_txt=True,
            save_conf=True,
            project=str(FRAMES_DIR),
            name=video_id,
            exist_ok=True,
            verbose=False,
        )
        if not predict_results:
            raise RuntimeError("Detection completed without results")

        output_dir = Path(predict_results[0].save_dir)
        originals_dir = output_dir / "originals"
        originals_dir.mkdir(parents=True, exist_ok=True)
        labels_dir = output_dir / "labels"
        detections_found = 0
        frames_kept = 0
        detected_frames: list[DetectedFrame] = []
        for frame_number, frame_path in enumerate(sampled_frames):
            label_path = labels_dir / f"{frame_path.stem}.txt"
            if not label_path.exists() or label_path.stat().st_size == 0:
                continue
            detections = parse_yolo_labels(frame_path, label_path, DEFAULT_CLASS_NAMES)
            detections_found += len(detections)
            frames_kept += 1
            source_copy = originals_dir / frame_path.name
            shutil.copy2(frame_path, source_copy)
            detected_frames.append(
                DetectedFrame(
                    frame_number=frame_number,
                    source_path=source_copy,
                    annotated_path=output_dir / frame_path.name,
                    label_path=label_path,
                    detections=detections,
                )
            )

        return ProcessResult(
            frames_seen=len(sampled_frames),
            frames_kept=frames_kept,
            detections_found=detections_found,
            output_dir=output_dir,
            detected_frames=detected_frames,
        )
    finally:
        shutil.rmtree(sampled_dir, ignore_errors=True)
