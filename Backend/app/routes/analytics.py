"""Analytics endpoint with daily / weekly / monthly aggregates."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import RecognitionRecord
from app.schemas.analytics import (
    AnalyticsResponse,
    DailyStatistic,
    PeriodStatistic,
    StatusCount,
)

router = APIRouter(prefix="/api", tags=["Analytics"])


@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)) -> AnalyticsResponse:
    """Return aggregate statistics and time-based breakdowns."""
    total_images = (
        db.query(func.count(func.distinct(RecognitionRecord.image_group_id))).scalar()
        or 0
    )

    total_plates = (
        db.query(func.count(RecognitionRecord.id))
        .filter(RecognitionRecord.status != "no_plate")
        .scalar()
        or 0
    )
    successful = (
        db.query(func.count(RecognitionRecord.id))
        .filter(RecognitionRecord.status == "success")
        .scalar()
        or 0
    )
    failed = (
        db.query(func.count(RecognitionRecord.id))
        .filter(RecognitionRecord.status.in_(["failed", "no_plate"]))
        .scalar()
        or 0
    )
    review = (
        db.query(func.count(RecognitionRecord.id))
        .filter(RecognitionRecord.status == "review")
        .scalar()
        or 0
    )

    avg_ocr = (
        db.query(func.avg(RecognitionRecord.ocr_confidence))
        .filter(RecognitionRecord.ocr_confidence.isnot(None))
        .scalar()
    )
    avg_detection = (
        db.query(func.avg(RecognitionRecord.detection_confidence))
        .filter(RecognitionRecord.detection_confidence.isnot(None))
        .scalar()
    )

    # --- Daily (grouped by calendar date) --------------------------------
    daily_rows = (
        db.query(
            func.date(RecognitionRecord.created_at).label("day"),
            func.count(RecognitionRecord.id),
            func.sum(case((RecognitionRecord.status == "success", 1), else_=0)),
            func.sum(
                case(
                    (RecognitionRecord.status.in_(["failed", "no_plate"]), 1),
                    else_=0,
                )
            ),
            func.sum(
                case(
                    (RecognitionRecord.status != "no_plate", 1),
                    else_=0,
                )
            ),
            func.avg(RecognitionRecord.ocr_confidence),
        )
        .group_by("day")
        .order_by("day")
        .all()
    )
    daily = [
        DailyStatistic(
            date=str(row[0]),
            total=int(row[1] or 0),
            successful=int(row[2] or 0),
            failed=int(row[3] or 0),
            plates_detected=int(row[4] or 0),
            average_ocr_confidence=round(float(row[5] or 0.0), 4),
        )
        for row in daily_rows
    ]

    # --- Weekly (ISO-ish week labels via SQLite strftime) -----------------
    weekly_rows = (
        db.query(
            func.strftime("%Y-W%W", RecognitionRecord.created_at).label("week"),
            func.count(RecognitionRecord.id),
            func.sum(case((RecognitionRecord.status == "success", 1), else_=0)),
            func.sum(
                case(
                    (RecognitionRecord.status.in_(["failed", "no_plate"]), 1),
                    else_=0,
                )
            ),
        )
        .group_by("week")
        .order_by("week")
        .all()
    )
    weekly = [
        PeriodStatistic(
            period=str(row[0]),
            total=int(row[1] or 0),
            successful=int(row[2] or 0),
            failed=int(row[3] or 0),
        )
        for row in weekly_rows
    ]

    # --- Monthly ----------------------------------------------------------
    monthly_rows = (
        db.query(
            func.strftime("%Y-%m", RecognitionRecord.created_at).label("month"),
            func.count(RecognitionRecord.id),
            func.sum(case((RecognitionRecord.status == "success", 1), else_=0)),
            func.sum(
                case(
                    (RecognitionRecord.status.in_(["failed", "no_plate"]), 1),
                    else_=0,
                )
            ),
        )
        .group_by("month")
        .order_by("month")
        .all()
    )
    monthly = [
        PeriodStatistic(
            period=str(row[0]),
            total=int(row[1] or 0),
            successful=int(row[2] or 0),
            failed=int(row[3] or 0),
        )
        for row in monthly_rows
    ]

    # --- Status distribution ---------------------------------------------
    status_rows = (
        db.query(RecognitionRecord.status, func.count(RecognitionRecord.id))
        .group_by(RecognitionRecord.status)
        .all()
    )
    status_distribution = [
        StatusCount(status=str(row[0]), count=int(row[1] or 0)) for row in status_rows
    ]

    return AnalyticsResponse(
        total_images_processed=int(total_images),
        total_plates_detected=int(total_plates),
        successful_recognitions=int(successful),
        failed_recognitions=int(failed),
        review_required=int(review),
        average_ocr_confidence=round(float(avg_ocr or 0.0), 4),
        average_detection_confidence=round(float(avg_detection or 0.0), 4),
        daily=daily,
        weekly=weekly,
        monthly=monthly,
        status_distribution=status_distribution,
    )
