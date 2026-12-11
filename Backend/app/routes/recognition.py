"""Image and video recognition endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_VIDEO_EXTENSIONS,
    MAX_UPLOAD_SIZE,
)
from app.database.database import get_db
from app.schemas.recognition import RecognitionResponse, VideoRecognitionResponse
from app.services.detection import ModelNotAvailableError
from app.services.ocr import OcrUnavailableError
from app.services.recognition import recognize_image_bytes
from app.services.video import recognize_video_bytes
from app.utils.file_utils import (
    UploadTooLargeError,
    UnsupportedFileTypeError,
    validate_extension,
)
from app.utils.image_utils import ImageValidationError

router = APIRouter(prefix="/api", tags=["Recognition"])


async def _read_limited_upload(file: UploadFile, allowed: set[str]) -> bytes:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file name provided")
    try:
        validate_extension(file.filename, allowed)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    # Reject obviously oversized uploads before reading them into memory.
    declared_size = getattr(file, "size", None)
    if declared_size and declared_size > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is "
            f"{MAX_UPLOAD_SIZE // (1024 * 1024)} MB.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(data) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is "
            f"{MAX_UPLOAD_SIZE // (1024 * 1024)} MB.",
        )
    return data


@router.post("/recognize", response_model=RecognitionResponse)
async def recognize_image(
    file: UploadFile = File(..., description="Vehicle image containing a number plate"),
    db: Session = Depends(get_db),
) -> RecognitionResponse:
    """Detect and read number plates from an uploaded image."""
    data = await _read_limited_upload(file, ALLOWED_IMAGE_EXTENSIONS)

    try:
        result = recognize_image_bytes(
            data,
            original_filename=file.filename or "upload.jpg",
            db=db,
        )
    except ModelNotAvailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OcrUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    return RecognitionResponse(**result)


@router.post("/recognize/video", response_model=VideoRecognitionResponse)
async def recognize_video(
    file: UploadFile = File(..., description="Video file to process"),
    frame_interval: Optional[float] = Query(
        default=None,
        gt=0,
        le=10,
        description="Seconds between sampled frames",
    ),
    max_frames: Optional[int] = Query(
        default=None,
        gt=0,
        le=600,
        description="Maximum number of sampled frames to process",
    ),
    db: Session = Depends(get_db),
) -> VideoRecognitionResponse:
    """Sample a video and return unique detected registration numbers."""
    data = await _read_limited_upload(file, ALLOWED_VIDEO_EXTENSIONS)

    try:
        result = recognize_video_bytes(
            data,
            original_filename=file.filename or "upload.mp4",
            db=db,
            frame_interval=frame_interval,
            max_frames=max_frames,
        )
    except ModelNotAvailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OcrUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    return VideoRecognitionResponse(**result)
