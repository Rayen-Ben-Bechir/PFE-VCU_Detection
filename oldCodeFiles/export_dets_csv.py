from ultralytics import YOLO
import cv2
import csv
from pathlib import Path

VIDEO = r"C:\Users\rayen\DownloadsVideos\road.mp4"
MODEL = r"C:\Users\rayen\Downloads\road-damage-yolo\runs\detect\road_damage_v1\weights\best.pt"
OUTCSV = r"C:\Users\rayen\Videos\road_detections.csv"

model = YOLO(MODEL)

cap = cv2.VideoCapture(VIDEO)
fps = cap.get(cv2.CAP_PROP_FPS)
if not fps or fps <= 0:
    raise RuntimeError("Could not read FPS from video")

rows = []
frame_idx = 0

# stream=True yields results sequentially
for r in model.predict(source=VIDEO, stream=True, conf=0.25, imgsz=640, device=0):
    t_sec = frame_idx / fps
    if r.boxes is not None and len(r.boxes) > 0:
        for b in r.boxes:
            cls = int(b.cls[0])
            conf = float(b.conf[0])
            x1, y1, x2, y2 = [float(x) for x in b.xyxy[0]]
            rows.append([frame_idx, t_sec, cls, conf, x1, y1, x2, y2])
    else:
        rows.append([frame_idx, t_sec, -1, 0.0, 0, 0, 0, 0])
    frame_idx += 1

Path(OUTCSV).parent.mkdir(parents=True, exist_ok=True)
with open(OUTCSV, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["frame", "t_sec", "class_id", "conf", "x1", "y1", "x2", "y2"])
    w.writerows(rows)

print("Saved:", OUTCSV)
print("FPS:", fps, "Frames:", frame_idx)