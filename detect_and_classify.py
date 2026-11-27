from __future__ import annotations

import argparse
import os
import shutil
import tempfile
from pathlib import Path

# Keep Ultralytics settings inside the repo so it does not touch the roaming profile.
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parent))

from ultralytics import YOLO

from backend.services.pipeline import sample_frames


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run YOLO detection on a video, then classify the detected crops."
    )
    parser.add_argument(
        "--video",
        required=True,
        help="Path to the input video.",
    )
    parser.add_argument(
        "--detect-model",
        default="yolo26n.pt",
        help="Path to the detection model.",
    )
    parser.add_argument(
        "--classify-model",
        default="yolov8n-cls.pt",
        help="Path to the classification model.",
    )
    parser.add_argument(
        "--project",
        default=r"runs",
        help="Root output directory for both runs.",
    )
    parser.add_argument(
        "--detect-name",
        default="predict_auto",
        help="Detection run name under the project directory.",
    )
    parser.add_argument(
        "--classify-name",
        default="predict_auto",
        help="Classification run name under the project directory.",
    )
    parser.add_argument(
        "--detect-imgsz",
        type=int,
        default=960,
        help="Image size for detection.",
    )
    parser.add_argument(
        "--classify-imgsz",
        type=int,
        default=224,
        help="Image size for classification.",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.25,
        help="Confidence threshold for detection.",
    )
    parser.add_argument(
        "--iou",
        type=float,
        default=0.7,
        help="IoU threshold for detection NMS.",
    )
    parser.add_argument(
        "--device",
        default="cpu",
        help="YOLO device string or id.",
    )
    parser.add_argument(
        "--sample-every-sec",
        type=float,
        default=1.0,
        help="Extract one frame every N seconds before detection.",
    )
    return parser.parse_args()


def collect_images(root: Path) -> list[Path]:
    images: list[Path] = []
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
            images.append(path)
    return sorted(images)


def extract_frames_every_n_seconds(video_path: Path, out_dir: Path, every_sec: float) -> list[Path]:
    return sample_frames(video_path, out_dir, every_sec)


def main() -> None:
    args = parse_args()

    video_path = Path(args.video)
    detect_model_path = Path(args.detect_model)
    classify_model_path = Path(args.classify_model)
    project_dir = Path(args.project)

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not detect_model_path.exists():
        raise FileNotFoundError(f"Detection model not found: {detect_model_path}")
    if not classify_model_path.exists():
        raise FileNotFoundError(f"Classification model not found: {classify_model_path}")

    sampled_frames_dir = Path(tempfile.mkdtemp(prefix="street_sign_frames_"))
    crop_dir = None
    try:
        sampled_frames = extract_frames_every_n_seconds(
            video_path=video_path,
            out_dir=sampled_frames_dir,
            every_sec=args.sample_every_sec,
        )
        if not sampled_frames:
            raise RuntimeError("No frames were sampled from the video.")

        detector = YOLO(str(detect_model_path))
        print(
            f"Running detection on {len(sampled_frames)} sampled frame(s) "
            f"from: {video_path}"
        )
        detect_results = detector.predict(
            source=str(sampled_frames_dir),
            imgsz=args.detect_imgsz,
            conf=args.conf,
            iou=args.iou,
            device=args.device,
            save=True,
            save_txt=True,
            save_crop=True,
            project=str(project_dir / "detect"),
            name=args.detect_name,
            exist_ok=True,
            verbose=True,
        )

        if not detect_results:
            raise RuntimeError("Detection finished without returning any results.")

        detect_run_dir = Path(detect_results[0].save_dir)
        crops_dir = detect_run_dir / "crops"
        if not crops_dir.exists():
            raise RuntimeError(f"No crops directory found at: {crops_dir}")

        crop_images = collect_images(crops_dir)
        if not crop_images:
            print("No detected crops were found, so classification will be skipped.")
            return

        crop_dir = Path(tempfile.mkdtemp(prefix="street_sign_crops_"))
        for idx, img in enumerate(crop_images):
            target = crop_dir / f"{idx:06d}_{img.name}"
            shutil.copy2(img, target)

        classifier = YOLO(str(classify_model_path))
        print(f"Running classification on {len(crop_images)} crops")
        classifier.predict(
            source=str(crop_dir),
            imgsz=args.classify_imgsz,
            device=args.device,
            save=True,
            project=str(project_dir / "classify"),
            name=args.classify_name,
            exist_ok=True,
            verbose=True,
        )

        print(f"Detection saved to: {detect_run_dir}")
        print(f"Sampled frames: {len(sampled_frames)}")
        print(f"Crops found: {len(crop_images)}")
    finally:
        shutil.rmtree(sampled_frames_dir, ignore_errors=True)
        if crop_dir is not None:
            shutil.rmtree(crop_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
