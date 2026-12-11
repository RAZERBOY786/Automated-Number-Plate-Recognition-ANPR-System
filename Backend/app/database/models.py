"""Database models for ANPR recognition history."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RecognitionRecord(Base):
    """One detected number plate / one recognition attempt.

    A single uploaded image may contain several plates. Each plate produces its
    own row, linked together by the shared ``image_group_id``.
    """

    __tablename__ = "recognition_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    image_group_id: Mapped[str] = mapped_column(
        String(64), index=True, default="", nullable=False
    )

    registration_number: Mapped[Optional[str]] = mapped_column(
        String(32), index=True, nullable=True
    )
    raw_ocr_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    detection_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ocr_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="failed", index=True, nullable=False
    )
    validation_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    processing_time: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    original_image_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    plate_image_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    # Bounding box is stored as a JSON string for portability.
    bounding_box: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source_type: Mapped[str] = mapped_column(String(16), default="image", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------
    def set_bounding_box(self, box: Optional[dict]) -> None:
        self.bounding_box = json.dumps(box) if box else None

    def get_bounding_box(self) -> Optional[dict]:
        if not self.bounding_box:
            return None
        try:
            return json.loads(self.bounding_box)
        except (TypeError, ValueError):
            return None
