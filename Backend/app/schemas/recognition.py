"""Pydantic schemas for recognition and model-status endpoints."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int


class PlateResult(BaseModel):
    registration_number: str = ""
    raw_text: str = ""
    detection_confidence: float = 0.0
    ocr_confidence: float = 0.0
    is_valid: bool = False
    validation_status: str = "invalid"
    validation_message: str = ""
    matched_format: Optional[str] = None
    is_low_confidence: bool = False
    status: str = "failed"
    processing_time: float = 0.0
    bounding_box: BoundingBox
    preprocessing_variant: Optional[str] = None
    original_image: Optional[str] = None
    plate_image: Optional[str] = None


class RecognitionResponse(BaseModel):
    success: bool
    total_plates_detected: int
    message: Optional[str] = None
    original_image: Optional[str] = None
    image_group_id: str = ""
    processing_time: float = 0.0
    results: list[PlateResult] = Field(default_factory=list)


class ModelStatusResponse(BaseModel):
    success: bool = True
    model_loaded: bool
    model_available: bool = False
    model_name: str
    device: str
    ocr_engine: str = "EasyOCR"
    ocr_loaded: bool
    ocr_languages: list[str] = Field(default_factory=list)
    ocr_gpu: bool = False
    detection_confidence_threshold: float
    detection_iou_threshold: float
    error: Optional[str] = None


class HealthResponse(BaseModel):
    success: bool = True
    message: str = "ANPR Backend is running"


class VideoPlate(BaseModel):
    registration_number: str = ""
    raw_text: str = ""
    detection_confidence: float = 0.0
    ocr_confidence: float = 0.0
    is_valid: bool = False
    validation_status: str = "invalid"
    validation_message: str = ""
    status: str = "failed"
    occurrences: int = 0
    first_frame: int = 0
    plate_image: Optional[str] = None


class VideoRecognitionResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    total_frames_read: int = 0
    sampled_frames: int = 0
    total_detections: int = 0
    unique_plates: list[VideoPlate] = Field(default_factory=list)
    video_path: Optional[str] = None
    image_group_id: str = ""
    processing_time: float = 0.0
