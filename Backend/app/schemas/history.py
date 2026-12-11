"""Pydantic schemas for recognition history endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.recognition import BoundingBox


class HistoryRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_group_id: str = ""
    registration_number: Optional[str] = None
    raw_ocr_text: Optional[str] = None
    detection_confidence: Optional[float] = None
    ocr_confidence: Optional[float] = None
    is_valid: bool = False
    status: str
    validation_message: Optional[str] = None
    processing_time: Optional[float] = None
    original_image_path: Optional[str] = None
    plate_image_path: Optional[str] = None
    bounding_box: Optional[BoundingBox] = None
    source_type: str = "image"
    created_at: datetime


class HistoryListResponse(BaseModel):
    success: bool = True
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[HistoryRecord] = Field(default_factory=list)


class DeleteResponse(BaseModel):
    success: bool
    message: str
    deleted_id: int
