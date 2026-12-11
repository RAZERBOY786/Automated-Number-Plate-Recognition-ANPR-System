"""API + pipeline tests using mocked detection and OCR."""

from __future__ import annotations

import numpy as np
import pytest

import app.services.recognition as recognition
from app.services.detection import DetectionResult
from app.services.ocr import OcrResult


def _fake_detect_single(image, conf=None, iou=None, model=None):
    crop = np.full((44, 150, 3), 255, dtype=np.uint8)
    return [
        DetectionResult(
            bounding_box={"x1": 20, "y1": 30, "x2": 170, "y2": 74},
            confidence=0.96,
            crop=crop,
        )
    ]


def _fake_detect_none(image, conf=None, iou=None, model=None):
    return []


def _fake_detect_two(image, conf=None, iou=None, model=None):
    crop = np.full((44, 150, 3), 255, dtype=np.uint8)
    return [
        DetectionResult(
            bounding_box={"x1": 10, "y1": 10, "x2": 160, "y2": 54},
            confidence=0.97,
            crop=crop,
        ),
        DetectionResult(
            bounding_box={"x1": 200, "y1": 100, "x2": 350, "y2": 144},
            confidence=0.80,
            crop=crop,
        ),
    ]


def _fake_ocr_valid(image, variant_name="original"):
    return OcrResult(
        raw_text="WB 06 AB 1234",
        registration_number="WB06AB1234",
        confidence=0.94,
    )


def _upload(client, sample_image_bytes, name="car.jpg"):
    return client.post(
        "/api/recognize",
        files={"file": (name, sample_image_bytes, "image/jpeg")},
    )


def test_recognize_image_success(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_single)
    monkeypatch.setattr(recognition, "recognize_text", _fake_ocr_valid)

    response = _upload(client, sample_image_bytes)
    assert response.status_code == 200
    body = response.json()

    assert body["success"] is True
    assert body["total_plates_detected"] == 1
    result = body["results"][0]
    assert result["registration_number"] == "WB06AB1234"
    assert result["is_valid"] is True
    assert result["status"] == "success"
    assert result["detection_confidence"] == pytest.approx(0.96)
    assert result["plate_image"].startswith("/uploads/processed/")


def test_recognize_multiple_plates(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_two)
    monkeypatch.setattr(recognition, "recognize_text", _fake_ocr_valid)

    response = _upload(client, sample_image_bytes)
    assert response.status_code == 200
    body = response.json()
    assert body["total_plates_detected"] == 2
    assert len(body["results"]) == 2

    history = client.get("/api/history").json()
    assert history["total"] == 2
    group_ids = {item["image_group_id"] for item in history["items"]}
    assert len(group_ids) == 1  # same uploaded image


def test_no_plate_detected(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_none)

    response = _upload(client, sample_image_bytes)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["total_plates_detected"] == 0
    assert "no number plate" in body["message"].lower()

    history = client.get("/api/history", params={"status": "no_plate"}).json()
    assert history["total"] == 1


def test_invalid_image_upload_returns_400(client):
    response = client.post(
        "/api/recognize",
        files={"file": ("broken.jpg", b"this-is-not-an-image", "image/jpeg")},
    )
    assert response.status_code == 400


def test_unsupported_extension_returns_415(client):
    response = client.post(
        "/api/recognize",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_empty_upload_returns_400(client):
    response = client.post(
        "/api/recognize",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert response.status_code == 400


def test_history_get_and_delete_flow(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_single)
    monkeypatch.setattr(recognition, "recognize_text", _fake_ocr_valid)
    _upload(client, sample_image_bytes)

    history = client.get("/api/history").json()
    assert history["total"] == 1
    record_id = history["items"][0]["id"]

    single = client.get(f"/api/history/{record_id}")
    assert single.status_code == 200
    assert single.json()["registration_number"] == "WB06AB1234"

    deleted = client.delete(f"/api/history/{record_id}")
    assert deleted.status_code == 200
    assert deleted.json()["success"] is True

    assert client.get(f"/api/history/{record_id}").status_code == 404


def test_analytics_after_recognition(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_single)
    monkeypatch.setattr(recognition, "recognize_text", _fake_ocr_valid)
    _upload(client, sample_image_bytes)

    analytics = client.get("/api/analytics").json()
    assert analytics["total_images_processed"] == 1
    assert analytics["total_plates_detected"] == 1
    assert analytics["successful_recognitions"] == 1
    assert analytics["average_ocr_confidence"] > 0
    assert len(analytics["daily"]) == 1


def test_csv_export(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_single)
    monkeypatch.setattr(recognition, "recognize_text", _fake_ocr_valid)
    _upload(client, sample_image_bytes)

    response = client.get("/api/history/export")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "registration_number" in response.text
    assert "WB06AB1234" in response.text


def test_delete_missing_record_returns_404(client):
    assert client.delete("/api/history/99999").status_code == 404


def test_history_pagination_and_search(client, sample_image_bytes, monkeypatch):
    monkeypatch.setattr(recognition, "detect_plates", _fake_detect_single)
    monkeypatch.setattr(recognition, "recognize_text", _fake_ocr_valid)
    for _ in range(3):
        _upload(client, sample_image_bytes)

    page1 = client.get("/api/history", params={"page": 1, "page_size": 2}).json()
    assert page1["total"] == 3
    assert page1["total_pages"] == 2
    assert len(page1["items"]) == 2

    search = client.get("/api/history", params={"search": "WB06"}).json()
    assert search["total"] == 3

    none = client.get("/api/history", params={"search": "ZZ99"}).json()
    assert none["total"] == 0
