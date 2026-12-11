"""EasyOCR wrapper. The reader is initialised exactly once and cached."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np

from app.config import (
    OCR_ALLOWLIST,
    OCR_LANGUAGES,
    OCR_LOW_CONFIDENCE,
    OCR_USE_GPU,
)


class OcrUnavailableError(RuntimeError):
    """Raised when the EasyOCR engine cannot be initialised."""


@dataclass
class OcrResult:
    raw_text: str
    registration_number: str
    confidence: float
    blocks: list[dict[str, Any]] = field(default_factory=list)
    is_low_confidence: bool = False
    engine_available: bool = True
    message: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw_text": self.raw_text,
            "registration_number": self.registration_number,
            "ocr_confidence": round(float(self.confidence), 4),
            "is_low_confidence": self.is_low_confidence,
            "message": self.message,
        }


_reader: Any = None
_reader_lock = threading.Lock()
_reader_error: Optional[str] = None


def get_reader(force: bool = False) -> Any:
    """Initialise (once) and return the EasyOCR reader."""
    global _reader, _reader_error

    if _reader is not None and not force:
        return _reader

    with _reader_lock:
        if _reader is not None and not force:
            return _reader
        try:
            import easyocr

            _reader = easyocr.Reader(OCR_LANGUAGES, gpu=OCR_USE_GPU, verbose=False)
            _reader_error = None
        except Exception as exc:  # pragma: no cover - depends on environment
            _reader_error = f"Failed to initialise EasyOCR: {exc}"
            raise OcrUnavailableError(_reader_error) from exc
    return _reader


def set_reader(reader: Any) -> None:
    """Inject a reader instance (used by tests)."""
    global _reader, _reader_error
    _reader = reader
    _reader_error = None


def is_reader_loaded() -> bool:
    return _reader is not None


def get_ocr_status() -> dict[str, Any]:
    return {
        "loaded": _reader is not None,
        "engine": "EasyOCR",
        "languages": OCR_LANGUAGES,
        "gpu": OCR_USE_GPU,
        "error": _reader_error,
    }


def _normalise_text(text: str) -> str:
    """Keep only letters, digits and single spaces; uppercase the result."""
    cleaned = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in text)
    cleaned = " ".join(cleaned.split())
    return cleaned.upper()


def _sort_blocks(blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort OCR blocks roughly left-to-right, top-to-bottom."""
    def _key(block: dict[str, Any]):
        bbox = block.get("bbox") or [[0, 0]]
        ys = [point[1] for point in bbox]
        xs = [point[0] for point in bbox]
        return (min(ys) if ys else 0, min(xs) if xs else 0)

    return sorted(blocks, key=_key)


def parse_easyocr_output(raw_results: Any, variant_name: str = "original") -> OcrResult:
    """Convert raw EasyOCR output into an :class:`OcrResult`."""
    blocks: list[dict[str, Any]] = []
    for item in raw_results or []:
        try:
            bbox, text, confidence = item[0], item[1], float(item[2])
        except (TypeError, ValueError, IndexError):
            continue
        if not str(text).strip():
            continue
        blocks.append(
            {
                "bbox": bbox,
                "text": str(text).strip(),
                "confidence": confidence,
                "variant": variant_name,
            }
        )

    if not blocks:
        return OcrResult(
            raw_text="",
            registration_number="",
            confidence=0.0,
            blocks=[],
            is_low_confidence=True,
            message="No readable text found",
        )

    ordered = _sort_blocks(blocks)
    raw_text = " ".join(block["text"] for block in ordered)
    total_weight = sum(max(1, len(block["text"])) for block in ordered)
    weighted_conf = (
        sum(block["confidence"] * max(1, len(block["text"])) for block in ordered)
        / total_weight
    )

    normalised = _normalise_text(raw_text)
    return OcrResult(
        raw_text=raw_text,
        registration_number=normalised.replace(" ", ""),
        confidence=float(weighted_conf),
        blocks=blocks,
        is_low_confidence=weighted_conf < OCR_LOW_CONFIDENCE,
    )


def recognize_text(image: np.ndarray, variant_name: str = "original") -> OcrResult:
    """Run EasyOCR on a single image variant."""
    if image is None or image.size == 0:
        return OcrResult(
            raw_text="",
            registration_number="",
            confidence=0.0,
            is_low_confidence=True,
            message="Empty image supplied to OCR",
        )

    reader = get_reader()
    try:
        raw_results = reader.readtext(
            image,
            detail=1,
            allowlist=OCR_ALLOWLIST,
            paragraph=False,
        )
    except Exception as exc:  # pragma: no cover - runtime engine failure
        return OcrResult(
            raw_text="",
            registration_number="",
            confidence=0.0,
            is_low_confidence=True,
            message=f"OCR engine error: {exc}",
        )

    return parse_easyocr_output(raw_results, variant_name=variant_name)
