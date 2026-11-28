"""Video processing utilities.

MVP: frame sampling is implemented in `app.py` `/video` route.
This module is a placeholder for extracting frame-by-frame processing into a reusable pipeline.
"""
import cv2


def sample_frames(video_path: str, step: int = 30, max_frames: int = 12):
    cap = cv2.VideoCapture(video_path)
    idx = 0
    yielded = 0
    while cap.isOpened() and yielded < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % step == 0:
            yield idx, frame
            yielded += 1
        idx += 1
    cap.release()
