"""Model and OCR engine status endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import (
    DETECTION_CONFIDENCE,
    DETECTION_IOU,
    MODEL_PATH,
    OCR_LANGUAGES,
    OCR_USE_GPU,
)
from app.schemas.recognition import ModelStatusResponse
from app.services.detection import get_model_status, load_model
from app.services.ocr import get_ocr_status

router = APIRouter(prefix="/api/model", tags=["Model"])


@router.get("/status", response_model=ModelStatusResponse)
def model_status(preload: bool = False) -> ModelStatusResponse:
    """Report whether the YOLO model and OCR engine are available/loaded."""
    model_error = None
    if preload:
        try:
            load_model()
        except Exception as exc:  # model missing or failed to load
            model_error = str(exc)

    model_info = get_model_status()
    ocr_info = get_ocr_status()

    return ModelStatusResponse(
        model_loaded=bool(model_info["loaded"]),
        model_available=MODEL_PATH.exists(),
        model_name=model_info["model_name"],
        device=model_info["device"],
        ocr_engine=ocr_info["engine"],
        ocr_loaded=bool(ocr_info["loaded"]),
        ocr_languages=OCR_LANGUAGES,
        ocr_gpu=OCR_USE_GPU,
        detection_confidence_threshold=DETECTION_CONFIDENCE,
        detection_iou_threshold=DETECTION_IOU,
        error=model_error or model_info.get("error") or ocr_info.get("error"),
    )
