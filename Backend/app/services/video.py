"""Video recognition: sample frames, detect plates and de-duplicate results.

Video processing is intentionally kept separate from the single-image pipeline.
It samples frames at a fixed interval (not every frame) to keep CPU usage sane.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Optional

import cv2

from app.config import (
    MAX_IMAGE_DIMENSION,
    MAX_UPLOAD_SIZE,
    VIDEO_FRAME_INTERVAL_SECONDS,
    VIDEO_MAX_FRAMES,
)
from app.database.models import RecognitionRecord
from app.services.detection import detect_plates
from app.services.recognition import analyze_plate_crop
from app.utils.file_utils import save_video_bytes, to_public_url
from app.utils.image_utils import encode_image, resize_image


def recognize_video_bytes(
    video_bytes: bytes,
    original_filename: str = "upload.mp4",
    db=None,
    model=None,
    frame_interval: Optional[float] = None,
    max_frames: Optional[int] = None,
) -> dict[str, Any]:
    """Process an uploaded video and return unique detected registration numbers."""
    started = time.perf_counter()
    image_group_id = uuid.uuid4().hex
    interval = VIDEO_FRAME_INTERVAL_SECONDS if frame_interval is None else frame_interval
    frame_limit = VIDEO_MAX_FRAMES if max_frames is None else max_frames

    saved_video = save_video_bytes(video_bytes, original_filename, max_size=MAX_UPLOAD_SIZE)
    video_url = to_public_url(saved_video)

    capture = cv2.VideoCapture(str(saved_video))
    if not capture.isOpened():
        return {
            "success": False,
            "message": "Unable to open the uploaded video",
            "total_frames_read": 0,
            "sampled_frames": 0,
            "total_detections": 0,
            "unique_plates": [],
            "processing_time": round(time.perf_counter() - started, 3),
        }

    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    step = max(1, int(round(fps * max(0.05, interval))))

    frame_index = 0
    sampled_frames = 0
    total_detections = 0
    unique: dict[str, dict[str, Any]] = {}

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break

            if frame_index % step == 0 and sampled_frames < frame_limit:
                sampled_frames += 1
                frame = resize_image(frame, MAX_IMAGE_DIMENSION)
                for detection in detect_plates(frame, model=model):
                    total_detections += 1
                    analysis = analyze_plate_crop(detection.crop)
                    analysis.detection = detection

                    key = analysis.validation.normalized_number or analysis.ocr.raw_text
                    if not key:
                        continue

                    if key not in unique:
                        plate_bytes = encode_image(analysis.variant.image, ".jpg")
                        from app.utils.file_utils import save_plate_image

                        saved_plate = save_plate_image(plate_bytes, ".jpg")
                        unique[key] = {
                            "registration_number": analysis.validation.normalized_number,
                            "raw_text": analysis.ocr.raw_text,
                            "detection_confidence": round(float(detection.confidence), 4),
                            "ocr_confidence": round(float(analysis.ocr.confidence), 4),
                            "is_valid": bool(analysis.validation.is_valid),
                            "validation_status": analysis.validation.status,
                            "validation_message": analysis.validation.validation_message,
                            "status": analysis.status,
                            "occurrences": 0,
                            "first_frame": frame_index,
                            "plate_image": to_public_url(saved_plate),
                        }
                    unique[key]["occurrences"] += 1

            frame_index += 1
    finally:
        capture.release()

    # Persist one history record per unique plate.
    if db is not None:
        for plate in unique.values():
            try:
                record = RecognitionRecord(
                    image_group_id=image_group_id,
                    registration_number=plate["registration_number"] or None,
                    raw_ocr_text=plate["raw_text"],
                    detection_confidence=plate["detection_confidence"],
                    ocr_confidence=plate["ocr_confidence"],
                    is_valid=plate["is_valid"],
                    status=plate["status"],
                    validation_message=plate["validation_message"],
                    processing_time=round(time.perf_counter() - started, 3),
                    original_image_path=video_url,
                    plate_image_path=plate["plate_image"],
                    source_type="video",
                )
                db.add(record)
            except Exception:
                db.rollback()
        try:
            db.commit()
        except Exception:
            db.rollback()

    plates = sorted(
        unique.values(), key=lambda item: item["occurrences"], reverse=True
    )
    return {
        "success": True if plates else False,
        "message": (
            f"Found {len(plates)} unique registration number(s)"
            if plates
            else "No number plate detected in the sampled frames"
        ),
        "total_frames_read": frame_index,
        "sampled_frames": sampled_frames,
        "total_detections": total_detections,
        "unique_plates": plates,
        "video_path": video_url,
        "image_group_id": image_group_id,
        "processing_time": round(time.perf_counter() - started, 3),
    }
