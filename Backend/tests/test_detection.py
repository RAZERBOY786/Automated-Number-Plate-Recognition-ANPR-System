"""Detection service tests using a fake YOLO model (no real weights needed)."""

from __future__ import annotations

import numpy as np
import pytest

from app.services import detection
from app.services.detection import (
    DetectionResult,
    ModelNotAvailableError,
    detect_plates,
)


class _FakeArray:
    def __init__(self, array):
        self._array = np.asarray(array)

    def cpu(self):
        return self

    def numpy(self):
        return self._array


class _FakeBoxes:
    def __init__(self, xyxy, conf, cls):
        self.xyxy = _FakeArray(xyxy)
        self.conf = _FakeArray(conf)
        self.cls = _FakeArray(cls)

    def __len__(self):
        return len(self.xyxy.numpy())


class _FakeResult:
    def __init__(self, boxes):
        self.boxes = boxes


class _FakeModel:
    names = {0: "number_plate"}

    def __init__(self, boxes=None):
        self._boxes = boxes

    def predict(self, source, **kwargs):
        return [_FakeResult(self._boxes)]


def test_detect_plates_returns_bounding_boxes_and_crops():
    image = np.zeros((400, 600, 3), dtype=np.uint8)
    boxes = _FakeBoxes(
        xyxy=[[10, 20, 110, 60], [200, 200, 320, 260]],
        conf=[0.96, 0.80],
        cls=[0, 0],
    )
    model = _FakeModel(boxes)

    results = detect_plates(image, model=model)

    assert len(results) == 2
    # Sorted by confidence descending.
    assert results[0].confidence == pytest.approx(0.96)
    assert results[0].bounding_box == {"x1": 10, "y1": 20, "x2": 110, "y2": 60}
    assert results[0].crop is not None
    assert results[0].crop.shape[2] == 3
    assert results[0].to_dict()["detected"] is True


def test_detect_plates_handles_no_detections():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    model = _FakeModel(_FakeBoxes(xyxy=[], conf=[], cls=[]))
    assert detect_plates(image, model=model) == []


def test_detect_plates_none_boxes():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    model = _FakeModel(None)
    assert detect_plates(image, model=model) == []


def test_missing_model_raises_error():
    detection.reset_model()
    with pytest.raises(ModelNotAvailableError):
        detection.load_model(path="./definitely_missing_model.pt")


def test_detection_result_serialisation():
    result = DetectionResult(
        bounding_box={"x1": 1, "y1": 2, "x2": 3, "y2": 4},
        confidence=0.5,
    )
    data = result.to_dict()
    assert data["confidence"] == 0.5
    assert data["bounding_box"]["x2"] == 3
