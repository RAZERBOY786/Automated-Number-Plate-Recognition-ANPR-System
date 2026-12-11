"""Recognition history endpoints: listing, search, export and deletion."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import RecognitionRecord
from app.schemas.history import (
    DeleteResponse,
    HistoryListResponse,
    HistoryRecord,
)

router = APIRouter(prefix="/api/history", tags=["History"])


def _to_history_record(record: RecognitionRecord) -> HistoryRecord:
    return HistoryRecord(
        id=record.id,
        image_group_id=record.image_group_id or "",
        registration_number=record.registration_number,
        raw_ocr_text=record.raw_ocr_text,
        detection_confidence=record.detection_confidence,
        ocr_confidence=record.ocr_confidence,
        is_valid=bool(record.is_valid),
        status=record.status,
        validation_message=record.validation_message,
        processing_time=record.processing_time,
        original_image_path=record.original_image_path,
        plate_image_path=record.plate_image_path,
        bounding_box=record.get_bounding_box(),
        source_type=record.source_type,
        created_at=record.created_at,
    )


def _build_query(
    db: Session,
    search: Optional[str],
    status: Optional[str],
    date_from: Optional[datetime],
    date_to: Optional[datetime],
    source_type: Optional[str],
):
    query = db.query(RecognitionRecord)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                RecognitionRecord.registration_number.ilike(pattern),
                RecognitionRecord.raw_ocr_text.ilike(pattern),
            )
        )
    if status:
        query = query.filter(RecognitionRecord.status == status)
    if source_type:
        query = query.filter(RecognitionRecord.source_type == source_type)
    if date_from:
        query = query.filter(RecognitionRecord.created_at >= date_from)
    if date_to:
        query = query.filter(RecognitionRecord.created_at <= date_to)
    return query


@router.get("/export")
def export_history_csv(
    search: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    source_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Download recognition history as a CSV file."""
    query = _build_query(db, search, status, date_from, date_to, source_type)
    records = query.order_by(RecognitionRecord.created_at.desc()).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "image_group_id",
            "registration_number",
            "raw_ocr_text",
            "detection_confidence",
            "ocr_confidence",
            "is_valid",
            "status",
            "validation_message",
            "processing_time",
            "original_image_path",
            "plate_image_path",
            "bounding_box",
            "source_type",
            "created_at",
        ]
    )
    for record in records:
        writer.writerow(
            [
                record.id,
                record.image_group_id,
                record.registration_number or "",
                record.raw_ocr_text or "",
                record.detection_confidence if record.detection_confidence is not None else "",
                record.ocr_confidence if record.ocr_confidence is not None else "",
                record.is_valid,
                record.status,
                record.validation_message or "",
                record.processing_time if record.processing_time is not None else "",
                record.original_image_path or "",
                record.plate_image_path or "",
                record.bounding_box or "",
                record.source_type,
                record.created_at.isoformat() if record.created_at else "",
            ]
        )

    buffer.seek(0)
    filename = f"anpr_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("", response_model=HistoryListResponse)
def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Search registration/raw text"),
    status: Optional[str] = Query(default=None, description="success, review, failed, no_plate"),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    source_type: Optional[str] = Query(default=None, description="image or video"),
    sort: str = Query(default="desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
) -> HistoryListResponse:
    """Return a paginated, searchable, filterable recognition history."""
    query = _build_query(db, search, status, date_from, date_to, source_type)

    total = query.count()
    order = (
        RecognitionRecord.created_at.asc()
        if sort == "asc"
        else RecognitionRecord.created_at.desc()
    )
    records = (
        query.order_by(order, RecognitionRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    total_pages = (total + page_size - 1) // page_size
    return HistoryListResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        items=[_to_history_record(record) for record in records],
    )


@router.get("/{record_id}", response_model=HistoryRecord)
def get_history_record(
    record_id: int, db: Session = Depends(get_db)
) -> HistoryRecord:
    """Return a single recognition record by id."""
    record = db.query(RecognitionRecord).filter(RecognitionRecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Recognition record not found")
    return _to_history_record(record)


@router.delete("/{record_id}", response_model=DeleteResponse)
def delete_history_record(
    record_id: int, db: Session = Depends(get_db)
) -> DeleteResponse:
    """Delete a single recognition record."""
    record = db.query(RecognitionRecord).filter(RecognitionRecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Recognition record not found")

    try:
        db.delete(record)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to delete record") from exc

    return DeleteResponse(
        success=True,
        message="Record deleted successfully",
        deleted_id=record_id,
    )
