"""Pydantic schemas for analytics endpoints."""

from __future__ import annotations

from typing import Union

from pydantic import BaseModel, Field


class DailyStatistic(BaseModel):
    date: str
    total: int = 0
    successful: int = 0
    failed: int = 0
    plates_detected: int = 0
    average_ocr_confidence: float = 0.0


class PeriodStatistic(BaseModel):
    period: str
    total: int = 0
    successful: int = 0
    failed: int = 0


class StatusCount(BaseModel):
    status: str
    count: int


class AnalyticsResponse(BaseModel):
    success: bool = True
    total_images_processed: int = 0
    total_plates_detected: int = 0
    successful_recognitions: int = 0
    failed_recognitions: int = 0
    review_required: int = 0
    average_ocr_confidence: float = 0.0
    average_detection_confidence: float = 0.0
    daily: list[DailyStatistic] = Field(default_factory=list)
    weekly: list[PeriodStatistic] = Field(default_factory=list)
    monthly: list[PeriodStatistic] = Field(default_factory=list)
    status_distribution: list[StatusCount] = Field(default_factory=list)
