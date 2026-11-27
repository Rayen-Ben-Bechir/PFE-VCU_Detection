from ultralytics import YOLO
from pathlib import Path

# Load model
model = YOLO(r"C:\Users\rayen\Downloads\road-damage-yolo\runs\detect\road_damage_v1\weights\best.pt")

# Run prediction with vid_stride parameter
# vid_stride=30 means process every 30th frame
# For 30 FPS video, this gives ~1 frame per second
results = model.predict(
    source=r"C:\Users\rayen\Downloads\VideosTestVCU\7for_ detected_already.mp4",
    imgsz=640,
    conf=0.25,
    device="cpu",
    save=True,
    save_txt=True,
    save_frames=True,
    vid_stride=25  # Adjust this based on your video FPS
)

print("Prediction complete!")