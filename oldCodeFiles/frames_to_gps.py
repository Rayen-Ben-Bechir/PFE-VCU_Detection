from pathlib import Path
from datetime import timezone
import pandas as pd
import gpxpy
import cv2
import re

# --------- EDIT THESE ----------
VIDEO_PATH  = r"C:\Users\rayen\Downloads\VideosTestVCU\TestReel3.mp4"
FRAMES_DIR  = r"C:\Users\rayen\Downloads\street-signs-detection\runs\detect\predict7\TestReel3_frames"
GPX_PATH    = r"C:\Users\rayen\Downloads\VideosTestVCU\TestReel3.gpx"
OUT_CSV     = r"C:\Users\rayen\Downloads\street-signs-detection\runs\detect\predict7\frames_with_gps.csv"

# If GPS logging started BEFORE video, use a negative offset.
# Example: GPS started 3 seconds before video => OFFSET_SEC = 3
# Example: video started 5 seconds before GPS => OFFSET_SEC = -5
OFFSET_SEC = 0
# -------------------------------

# 1) Read FPS from video
cap = cv2.VideoCapture(VIDEO_PATH)
fps = cap.get(cv2.CAP_PROP_FPS)
if not fps or fps <= 0:
    raise RuntimeError(f"Could not read FPS from video: {VIDEO_PATH}")
cap.release()

# 2) Load GPX points
times, lats, lons = [], [], []
with open(GPX_PATH, "r", encoding="utf-8") as f:
    gpx = gpxpy.parse(f)

for trk in gpx.tracks:
    for seg in trk.segments:
        for p in seg.points:
            if p.time is None:
                continue
            t = p.time
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            times.append(pd.Timestamp(t))
            lats.append(p.latitude)
            lons.append(p.longitude)

g = pd.DataFrame({"time": times, "lat": lats, "lon": lons}).sort_values("time")
if len(g) < 2:
    raise RuntimeError("Not enough GPX points with timestamps.")

# 3) Determine video start time in GPX timeline (simple assumption)
video_start = g["time"].iloc[0] + pd.Timedelta(seconds=OFFSET_SEC)

# 4) List frame images and map each to a time
frames_dir = Path(FRAMES_DIR)
def frame_num(p: Path):
    m = re.search(r"(\d+)$", p.stem)  # last number at end of stem
    return int(m.group(1)) if m else -1

frame_imgs = [*frames_dir.glob("*.jpg"), *frames_dir.glob("*.jpeg"), *frames_dir.glob("*.png")]
frame_imgs = sorted(frame_imgs, key=frame_num)
if not frame_imgs:
    raise RuntimeError(f"No frames found in: {FRAMES_DIR}")

rows = []
for idx, img in enumerate(frame_imgs):
    t_sec = idx / fps
    t_abs = video_start + pd.to_timedelta(t_sec, unit="s")
    rows.append((img.name, idx, t_sec, t_abs))

d = pd.DataFrame(rows, columns=["frame_file", "frame_index", "t_sec", "time"]).sort_values("time")

# 5) Force identical dtype: datetime64[ns, UTC]
d["time"] = pd.to_datetime(d["time"], utc=True).astype("datetime64[ns, UTC]")
g["time"] = pd.to_datetime(g["time"], utc=True).astype("datetime64[ns, UTC]")

d = d.sort_values("time")
g = g.sort_values("time")

# 6) Join each frame time to nearest GPS point
d = pd.merge_asof(
    d, g, on="time",
    direction="nearest",
    tolerance=pd.Timedelta("2s")
)

d.to_csv(OUT_CSV, index=False)
print("Saved:", OUT_CSV)
print("FPS:", fps)
print("Frames:", len(frame_imgs))
print("Frames missing GPS:", d["lat"].isna().sum())