"""End-to-end number plate recognition pipeline."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np

from app.config import (
    MAX_IMAGE_DIMENSION,
    OCR_LOW_CONFIDENCE,
)
from app.database.models import RecognitionRecord
from app.services.detection import DetectionResult, detect_plates
from app.services.ocr import OcrResult, recognize_text
from app.services.preprocessing import (
    PreprocessedVariant,
    preprocess_plate,
)
from app.services.validation import ValidationResult, validate_registration
from app.utils.file_utils import save_image_bytes, save_plate_image, to_public_url
from app.utils.image_utils import decode_image_bytes, encode_image


@dataclass
class PlateAnalysis:
    detection: DetectionResult
    ocr: OcrResult
    validation: ValidationResult
    variant: PreprocessedVariant
    variant_name: str
    processing_time: float = 0.0
    plate_image_path: Optional[str] = None
    plate_image_url: Optional[str] = None

    @property
    def status(self) -> str:
        if self.validation.is_valid:
            return "success"
        if self.validation.status == "uncertain":
            return "review"
        return "failed"


@dataclass
class RecognitionOutcome:
    success: bool
    total_plates_detected: int
    results: list[dict[str, Any]] = field(default_factory=list)
    message: Optional[str] = None
    original_image_url: Optional[str] = None
    image_group_id: str = ""
    processing_time: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "total_plates_detected": self.total_plates_detected,
            "message": self.message,
            "original_image": self.original_image_url,
            "image_group_id": self.image_group_id,
            "processing_time": round(self.processing_time, 3),
            "results": self.results,
        }


_STATUS_RANK = {"valid": 2, "uncertain": 1, "invalid": 0}


def _analyse_plate_crop(crop: np.ndarray) -> PlateAnalysis:
    """Try several preprocessing variants and keep the best OCR result."""
    started = time.perf_counter()
    variants = preprocess_plate(crop)

    best: Optional[tuple[PlateAnalysis, tuple]] = None

    # Try the most useful variants first; stop early on a confident valid read.
    ordered = variants[:4]
    remaining = variants[4:]

    def _evaluate(variant: PreprocessedVariant) -> None:
        nonlocal best
        ocr = recognize_text(variant.image, variant.name)
        validation = validate_registration(ocr.registration_number, ocr.confidence)
        score = (
            _STATUS_RANK.get(validation.status, 0),
            round(ocr.confidence, 4),
            len(ocr.registration_number),
        )
        analysis = PlateAnalysis(
            detection=None,  # filled by caller
            ocr=ocr,
            validation=validation,
            variant=variant,
            variant_name=variant.name,
        )
        if best is None or score > best[1]:
            best = (analysis, score)

    for variant in ordered:
        _evaluate(variant)
        if best and best[0].validation.status == "valid" and best[0].ocr.confidence >= OCR_LOW_CONFIDENCE:
            break

    if not (best and best[0].validation.status == "valid" and best[0].ocr.confidence >= OCR_LOW_CONFIDENCE):
        for variant in remaining:
            _evaluate(variant)

    # ``variants`` is never empty for a non-empty crop.
    analysis = best[0] if best else PlateAnalysis(
        detection=None,
        ocr=OcrResult("", "", 0.0),
        validation=validate_registration(""),
        variant=variants[0],
        variant_name=variants[0].name,
    )
    analysis.processing_time = time.perf_counter() - started
    return analysis


def analyze_plate_crop(crop: np.ndarray) -> PlateAnalysis:
    """Public wrapper used by the video pipeline."""
    return _analyse_plate_crop(crop)


def _persist_record(
    db,
    *,
    image_group_id: str,
    analysis: Optional[PlateAnalysis],
    detection: Optional[DetectionResult],
    original_url: Optional[str],
    processing_time: float,
    source_type: str = "image",
    forced_status: Optional[str] = None,
    message: Optional[str] = None,
) -> None:
    """Save one detection attempt to the database (best-effort)."""
    if db is None:
        return

    try:
        bbox = detection.bounding_box if detection else None
        if analysis is None:
            record = RecognitionRecord(
                image_group_id=image_group_id,
                registration_number=None,
                raw_ocr_text="",
                detection_confidence=None,
                ocr_confidence=None,
                is_valid=False,
                status=forced_status or "failed",
                validation_message=message or "No number plate detected",
                processing_time=processing_time,
                original_image_path=original_url,
                plate_image_path=None,
                source_type=source_type,
            )
            record.set_bounding_box(bbox)
        else:
            record = RecognitionRecord(
                image_group_id=image_group_id,
                registration_number=analysis.validation.normalized_number or None,
                raw_ocr_text=analysis.ocr.raw_text,
                detection_confidence=float(analysis.detection.confidence),
                ocr_confidence=float(analysis.ocr.confidence),
                is_valid=bool(analysis.validation.is_valid),
                status=forced_status or analysis.status,
                validation_message=analysis.validation.validation_message,
                processing_time=processing_time,
                original_image_path=original_url,
                plate_image_path=analysis.plate_image_url,
                source_type=source_type,
            )
            record.set_bounding_box(bbox)

        db.add(record)
        db.commit()
    except Exception:
        # Never fail a recognition request because history could not be saved.
        db.rollback()


def recognize_image_bytes(
    image_bytes: bytes,
    original_filename: str = "upload.jpg",
    db=None,
    model=None,
    save_original: bool = True,
) -> dict[str, Any]:
    """Run the full recognition pipeline on uploaded image bytes.

    Returns a JSON-serialisable dict matching the API response schema.
    """
    overall_start = time.perf_counter()
    image_group_id = uuid.uuid4().hex

    # Validate + decode (raises ImageValidationError on corrupt input).
    image = decode_image_bytes(image_bytes, max_dimension=MAX_IMAGE_DIMENSION)

    # Save the original upload (if a DB/session is not required this still runs).
    original_url: Optional[str] = None
    if save_original:
        saved_original = save_image_bytes(image_bytes, original_filename, max_size=10**12)
        original_url = to_public_url(saved_original)

    detections = detect_plates(image, model=model)

    if not detections:
        _persist_record(
            db,
            image_group_id=image_group_id,
            analysis=None,
            detection=None,
            original_url=original_url,
            processing_time=time.perf_counter() - overall_start,
            forced_status="no_plate",
            message="No number plate detected in the image",
        )
        return RecognitionOutcome(
            success=False,
            total_plates_detected=0,
            results=[],
            message="No number plate detected in the image",
            original_image_url=original_url,
            image_group_id=image_group_id,
            processing_time=time.perf_counter() - overall_start,
        ).to_dict()

    results: list[dict[str, Any]] = []
    for detection in detections:
        analysis = _analyse_plate_crop(detection.crop)
        analysis.detection = detection

        # Save the chosen (best) preprocessing variant as the plate image.
        plate_bytes = encode_image(analysis.variant.image, ".jpg")
        saved_plate = save_plate_image(plate_bytes, ".jpg")
        analysis.plate_image_path = str(saved_plate)
        analysis.plate_image_url = to_public_url(saved_plate)

        result = {
            "registration_number": analysis.validation.normalized_number,
            "raw_text": analysis.ocr.raw_text,
            "detection_confidence": round(float(detection.confidence), 4),
            "ocr_confidence": round(float(analysis.ocr.confidence), 4),
            "is_valid": bool(analysis.validation.is_valid),
            "validation_status": analysis.validation.status,
            "validation_message": analysis.validation.validation_message,
            "matched_format": analysis.validation.matched_format,
            "is_low_confidence": bool(analysis.ocr.is_low_confidence),
            "status": analysis.status,
            "processing_time": round(analysis.processing_time, 3),
            "bounding_box": detection.bounding_box,
            "preprocessing_variant": analysis.variant_name,
            "original_image": original_url,
            "plate_image": analysis.plate_image_url,
        }
        results.append(result)

        _persist_record(
            db,
            image_group_id=image_group_id,
            analysis=analysis,
            detection=detection,
            original_url=original_url,
            processing_time=analysis.processing_time,
        )

    return RecognitionOutcome(
        success=True,
        total_plates_detected=len(results),
        results=results,
        message=f"Detected {len(results)} number plate(s)",
        original_image_url=original_url,
        image_group_id=image_group_id,
        processing_time=time.perf_counter() - overall_start,
    ).to_dict()
