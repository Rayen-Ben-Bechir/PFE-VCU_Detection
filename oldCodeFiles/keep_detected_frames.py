from pathlib import Path
import shutil

pred_dir = Path(r"C:\Users\rayen\Downloads\street-signs-detection\runs\detect\predict7\TestReel3_frames")
labels_dir = Path(r"C:\Users\rayen\Downloads\street-signs-detection\runs\detect\predict7\labels")

out_dir = pred_dir / "frames_with_detections"
out_dir.mkdir(exist_ok=True)

# collect frame images recursively (Ultralytics may store them in subfolders)
images = []
for ext in ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp"):
    images.extend(pred_dir.rglob(ext))
images = sorted(images)

kept = 0
missing_labels = 0

for img in images:
    label = labels_dir / f"{img.stem}.txt"
    if not label.exists():
        missing_labels += 1
        continue

    if label.stat().st_size > 0:
        shutil.copy2(img, out_dir / img.name)
        kept += 1

print("Predict folder:      ", pred_dir)
print("Labels folder:       ", labels_dir)
print("Total frames found:  ", len(images))
print("Frames kept:         ", kept)
print("Missing label files: ", missing_labels)
print("Output folder:       ", out_dir)