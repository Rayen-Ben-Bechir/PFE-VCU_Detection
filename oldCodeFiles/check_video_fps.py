import cv2

video_path = r"C:\Users\rayen\Downloads\VideosTestVCU\7for_ detected_already.mp4"
cap = cv2.VideoCapture(video_path)
fps = cap.get(cv2.CAP_PROP_FPS)
print(f"Video FPS: {fps}")
cap.release()

#Formula: vid_stride = video_fps × desired_seconds_between_frames

#If your video is 30 FPS and you want 1 frame per second → vid_stride = 30 × 1 = 30
#If your video is 25 FPS and you want 1 frame per second → vid_stride = 25 × 1 = 25
#If your video is 60 FPS and you want 1 frame per second → vid_stride = 60 × 1 = 60