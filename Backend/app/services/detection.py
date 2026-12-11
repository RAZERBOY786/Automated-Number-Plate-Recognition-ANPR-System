"""Number plate detection using a trained Ultralytics YOLO model.

The model is loaded lazily and cached so it is only ever initialised once per
process. If the model file is missing the rest of the API still works, and
detection endpoints return a clear error instead of crashing at start-up.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np

from app.config import (
    DETECTION_CONFIDENCE,
    DETECTION_IOU,
    DEVICE,
    MODEL_PATH,
    YOLO_IMAGE_SIZE,
)
from app.utils.image_utils import crop_image


class ModelNotAvailableError(RuntimeError):
    """Raised when the detection model has not been trained/placed yet."""


@dataclass
class DetectionResult:
    """A single detected number plate."""

    bounding_box: dict[str, int]
    confidence: float
    class_id: int = 0
    class_name: str = "number_plate"
    crop: Optional[np.ndarray] = None

    def to_dict(self, include_crop: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "detected": True,
            "confidence": round(float(self.confidence), 4),
            "class_id": self.class_id,
            "class_name": self.class_name,
            "bounding_box": self.bounding_box,
        }
        if include_crop and self.crop is not None:
            data["crop_shape"] = list(self.crop.shape)
        return data


# ---------------------------------------------------------------------------
# Cached model state
# ---------------------------------------------------------------------------
_model: Any = None
_model_lock = threading.Lock()
_model_load_error: Optional[str] = None


def is_model_loaded() -> bool:
    return _model is not None


def load_model(path: Optional[str] = None, force: bool = False) -> Any:
    """Load and cache the YOLO model. Raises ``ModelNotAvailableError``."""
    global _model, _model_load_error

    if _model is not None and not force:
        return _model

    model_path = MODEL_PATH if path is None else path
    with _model_lock:
        if _model is not None and not force:
            return _model

        from pathlib import Path

        if not Path(model_path).exists():
            _model_load_error = (
                f"Model file not found at '{model_path}'. Train a model with "
                f"'python scripts/train.py' or place a trained best.pt there."
            )
            raise ModelNotAvailableError(_model_load_error)

        try:
            from ultralytics import YOLO

            _model = YOLO(str(model_path))
            _model_load_error = None
        except Exception as exc:  # pragma: no cover - depends on environment
            _model_load_error = f"Failed to load YOLO model: {exc}"
            raise ModelNotAvailableError(_model_load_error) from exc

    return _model


def set_model(model: Any) -> None:
    """Inject a model instance (used by tests)."""
    global _model, _model_load_error
    _model = model
    _model_load_error = None


def reset_model() -> None:
    global _model, _model_load_error
    _model = None
    _model_load_error = None


def get_model_status() -> dict[str, Any]:
    return {
        "loaded": _model is not None,
        "model_name": MODEL_PATH.name,
        "model_path": str(MODEL_PATH),
        "device": DEVICE,
        "error": _model_load_error,
    }


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------
def _class_name(model: Any, class_id: int) -> str:
    names = getattr(model, "names", {}) or {}
    if isinstance(names, dict):
        return str(names.get(class_id, class_id))
    if isinstance(names, (list, tuple)) and 0 <= class_id < len(names):
        return str(names[class_id])
    return "number_plate"


def detect_plates(
    image: np.ndarray,
    conf: Optional[float] = None,
    iou: Optional[float] = None,
    model: Any = None,
) -> list[DetectionResult]:
    """Run detection on a BGR image and return a list of plate detections."""
    if image is None or image.size == 0:
        raise ValueError("Empty image passed to detector")

    active_model = model if model is not None else load_model()
    conf_threshold = DETECTION_CONFIDENCE if conf is None else conf
    iou_threshold = DETECTION_IOU if iou is None else iou

    results = active_model.predict(
        source=image,
        conf=conf_threshold,
        iou=iou_threshold,
        imgsz=YOLO_IMAGE_SIZE,
        device=DEVICE,
        verbose=False,
    )

    detections: list[DetectionResult] = []
    if not results:
        return detections

    boxes = getattr(results[0], "boxes", None)
    if boxes is None or len(boxes) == 0:
        return detections

    xyxy = boxes.xyxy.cpu().numpy()
    confidences = boxes.conf.cpu().numpy()
    classes = boxes.cls.cpu().numpy().astype(int)

    height, width = image.shape[:2]
    for coords, score, class_id in zip(xyxy, confidences, classes):
        x1, y1, x2, y2 = (
            int(max(0, min(coords[0], width - 1))),
            int(max(0, min(coords[1], height - 1))),
            int(max(0, min(coords[2], width))),
            int(max(0, min(coords[3], height))),
        )
        if x2 <= x1 or y2 <= y1:
            continue
        bbox = {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
        detections.append(
            DetectionResult(
                bounding_box=bbox,
                confidence=float(score),
                class_id=int(class_id),
                class_name=_class_name(active_model, int(class_id)),
                crop=crop_image(image, (x1, y1, x2, y2)),
            )
        )

    # Highest-confidence plates first.
    detections.sort(key=lambda d: d.confidence, reverse=True)
    return detections
