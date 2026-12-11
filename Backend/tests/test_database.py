"""Direct database model tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.database.database import SessionLocal
from app.database.models import RecognitionRecord


def _make_record(**overrides) -> RecognitionRecord:
    defaults = dict(
        image_group_id="group-1",
        registration_number="WB06AB1234",
        raw_ocr_text="WB 06 AB 1234",
        detection_confidence=0.9,
        ocr_confidence=0.8,
        is_valid=True,
        status="success",
        processing_time=1.2,
        original_image_path="/uploads/original/a.jpg",
        plate_image_path="/uploads/processed/a_plate.jpg",
        source_type="image",
        created_at=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    record = RecognitionRecord(**defaults)
    record.set_bounding_box({"x1": 1, "y1": 2, "x2": 3, "y2": 4})
    return record


def test_insert_and_read_record():
    db = SessionLocal()
    try:
        record = _make_record()
        db.add(record)
        db.commit()
        db.refresh(record)

        assert record.id is not None
        assert record.get_bounding_box() == {"x1": 1, "y1": 2, "x2": 3, "y2": 4}
        assert record.created_at is not None
    finally:
        db.close()


def test_multiple_plates_share_group_id():
    db = SessionLocal()
    try:
        db.add(_make_record(registration_number="WB06AB1234"))
        db.add(_make_record(registration_number="MH12DE1433"))
        db.commit()

        records = (
            db.query(RecognitionRecord)
            .filter(RecognitionRecord.image_group_id == "group-1")
            .all()
        )
        assert len(records) == 2
    finally:
        db.close()


def test_analytics_aggregates_multiple_statuses(client):
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        db.add(_make_record(status="success", created_at=now))
        db.add(
            _make_record(
                status="failed",
                is_valid=False,
                registration_number=None,
                ocr_confidence=0.2,
                created_at=now - timedelta(days=1),
            )
        )
        db.add(
            _make_record(
                status="no_plate",
                is_valid=False,
                registration_number=None,
                detection_confidence=None,
                ocr_confidence=None,
                created_at=now,
            )
        )
        db.commit()
    finally:
        db.close()

    analytics = client.get("/api/analytics").json()
    assert analytics["total_images_processed"] >= 1
    assert analytics["successful_recognitions"] == 1
    assert analytics["failed_recognitions"] == 2
    assert len(analytics["daily"]) >= 1
    statuses = {item["status"]: item["count"] for item in analytics["status_distribution"]}
    assert statuses.get("success") == 1
