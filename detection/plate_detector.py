from dataclasses import dataclass
from typing import List
import cv2
import numpy as np

try:
    from ultralytics import YOLO
except Exception:  # pragma: no cover
    YOLO = None


@dataclass
class PlateDetection:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float
    label: str = "plate"


class PlateDetector:
    def __init__(self, model_path: str):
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

    def detect(self, image_bgr) -> List[PlateDetection]:
        if self.model is not None:
            return self._detect_yolo(image_bgr)
        return self._detect_contours(image_bgr)

    def _detect_yolo(self, image_bgr) -> List[PlateDetection]:
        results = self.model.predict(image_bgr, verbose=False, conf=0.25)
        detections: List[PlateDetection] = []
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                conf = float(box.conf[0])
                detections.append(PlateDetection(x1, y1, x2, y2, conf, "plate"))
        return detections

    def _detect_contours(self, image_bgr) -> List[PlateDetection]:
        """Fallback heuristic for MVP/demo when no trained plate weights are present."""
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        blur = cv2.bilateralFilter(gray, 11, 17, 17)
        edged = cv2.Canny(blur, 30, 200)
        contours, _ = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:30]
        h_img, w_img = gray.shape[:2]
        candidates = []
        for c in contours:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) < 4:
                continue
            x, y, w, h = cv2.boundingRect(approx)
            if w < 60 or h < 20:
                continue
            aspect = w / float(h)
            area = w * h
            if 2.0 <= aspect <= 6.5 and area > 1500 and w < w_img * 0.95:
                # Heuristic confidence - not a trained model score.
                conf = min(0.55, 0.2 + (area / (w_img * h_img)))
                candidates.append(PlateDetection(x, y, x + w, y + h, float(conf), "plate-candidate"))
        # Deduplicate overlapping boxes roughly
        candidates.sort(key=lambda d: d.confidence, reverse=True)
        selected = []
        for cand in candidates:
            if all(_iou(cand, s) < 0.3 for s in selected):
                selected.append(cand)
            if len(selected) >= 5:
                break
        return selected


def _iou(a: PlateDetection, b: PlateDetection):
    ix1, iy1 = max(a.x1, b.x1), max(a.y1, b.y1)
    ix2, iy2 = min(a.x2, b.x2), min(a.y2, b.y2)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = max(0, a.x2 - a.x1) * max(0, a.y2 - a.y1)
    area_b = max(0, b.x2 - b.x1) * max(0, b.y2 - b.y1)
    return inter / float(area_a + area_b - inter + 1e-6)


def draw_plate_detections(image_bgr, detections: List[PlateDetection], color=(0, 255, 0)):
    out = image_bgr.copy()
    for d in detections:
        cv2.rectangle(out, (d.x1, d.y1), (d.x2, d.y2), color, 2)
        cv2.putText(out, f"{d.label} {d.confidence:.2f}", (d.x1, max(20, d.y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return out
