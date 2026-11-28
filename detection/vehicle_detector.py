from dataclasses import dataclass
from typing import List, Optional
import cv2

try:
    from ultralytics import YOLO
except Exception:  # pragma: no cover
    YOLO = None


VEHICLE_CLASSES = {"car", "motorcycle", "bus", "truck"}


@dataclass
class Detection:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float
    label: str


class VehicleDetector:
    def __init__(self, model_path: str = "yolov8n.pt"):
        self.model_path = model_path
        self.model = None
        self.error = None
        if YOLO is not None:
            try:
                self.model = YOLO(model_path)
            except Exception as e:
                self.error = str(e)
        else:
            self.error = "ultralytics not installed"

    @property
    def available(self):
        return self.model is not None

    def detect(self, image_bgr) -> List[Detection]:
        if self.model is None:
            return []
        results = self.model.predict(image_bgr, verbose=False, conf=0.25)
        detections: List[Detection] = []
        for r in results:
            names = r.names or {}
            for box in r.boxes:
                cls_id = int(box.cls[0])
                label = names.get(cls_id, str(cls_id))
                if label not in VEHICLE_CLASSES:
                    continue
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                conf = float(box.conf[0])
                detections.append(Detection(x1, y1, x2, y2, conf, label))
        return detections


def draw_detections(image_bgr, detections: List[Detection], color=(0, 180, 255)):
    out = image_bgr.copy()
    for d in detections:
        cv2.rectangle(out, (d.x1, d.y1), (d.x2, d.y2), color, 2)
        text = f"{d.label} {d.confidence:.2f}"
        cv2.putText(out, text, (d.x1, max(20, d.y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return out
