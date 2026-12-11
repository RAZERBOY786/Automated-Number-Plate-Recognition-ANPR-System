"""Health, model-status and analytics (empty DB) tests."""

from __future__ import annotations


def test_health_check(client):
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert "running" in body["message"].lower()


def test_api_health_alias(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_model_status_reports_state(client):
    response = client.get("/api/model/status")
    assert response.status_code == 200
    body = response.json()
    assert "model_loaded" in body
    assert "model_available" in body
    assert body["ocr_engine"] == "EasyOCR"
    # No real model exists in the test environment.
    assert body["model_available"] is False


def test_analytics_empty_database(client):
    response = client.get("/api/analytics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_images_processed"] == 0
    assert body["total_plates_detected"] == 0
    assert body["daily"] == []
    assert body["weekly"] == []
    assert body["monthly"] == []


def test_openapi_docs_available(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/recognize" in response.json()["paths"]
