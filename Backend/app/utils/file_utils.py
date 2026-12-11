"""File-system helpers for safe uploads and unique filenames."""

from __future__ import annotations

import re
import uuid
from datetime import datetime
from pathlib import Path

from app.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ORIGINAL_DIR,
    PROCESSED_DIR,
    UPLOADS_URL_PREFIX,
    VIDEO_DIR,
)


class UploadTooLargeError(ValueError):
    """Raised when an uploaded file exceeds the configured maximum size."""


class UnsupportedFileTypeError(ValueError):
    """Raised when an upload has a disallowed extension."""


def sanitize_filename(name: str) -> str:
    """Return a filesystem-safe version of ``name`` (no path components)."""
    # Take only the final component to prevent path traversal.
    name = Path(name).name
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return name or "file"


def unique_filename(original_name: str, prefix: str = "") -> str:
    """Build a unique, safe filename that keeps the original extension."""
    safe = sanitize_filename(original_name)
    suffix = Path(safe).suffix.lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = uuid.uuid4().hex[:10]
    stem = f"{prefix}{timestamp}_{token}"
    return f"{stem}{suffix}"


def validate_extension(filename: str, allowed: set[str]) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in allowed or suffix == "":
        allowed_str = ", ".join(sorted(allowed))
        raise UnsupportedFileTypeError(
            f"Unsupported file type '{suffix or 'unknown'}'. Allowed: {allowed_str}"
        )
    return suffix


def save_bytes(data: bytes, destination: Path, max_size: int) -> Path:
    """Persist bytes to disk after enforcing the maximum upload size."""
    if len(data) > max_size:
        raise UploadTooLargeError(
            f"File is too large. Maximum allowed size is {max_size // (1024 * 1024)} MB."
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return destination


def save_image_bytes(data: bytes, original_name: str, max_size: int) -> Path:
    """Validate extension, generate a unique name and save an uploaded image."""
    validate_extension(original_name, ALLOWED_IMAGE_EXTENSIONS)
    filename = unique_filename(original_name, prefix="img_")
    return save_bytes(data, ORIGINAL_DIR / filename, max_size)


def save_plate_image(image_bytes: bytes, extension: str = ".jpg") -> Path:
    """Save a processed/cropped plate image to uploads/processed."""
    filename = unique_filename(f"plate{extension}", prefix="plate_")
    path = PROCESSED_DIR / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image_bytes)
    return path


def save_video_bytes(data: bytes, original_name: str, max_size: int) -> Path:
    """Validate and save an uploaded video file."""
    from app.config import ALLOWED_VIDEO_EXTENSIONS

    validate_extension(original_name, ALLOWED_VIDEO_EXTENSIONS)
    filename = unique_filename(original_name, prefix="vid_")
    return save_bytes(data, VIDEO_DIR / filename, max_size)


def to_public_url(path: Path | str) -> str:
    """Convert an absolute path under uploads/ into a public URL path.

    Only the relative part after ``uploads/`` is exposed so internal server
    paths never leak to clients.
    """
    path = Path(path)
    for base, prefix in (
        (ORIGINAL_DIR, "original"),
        (PROCESSED_DIR, "processed"),
        (VIDEO_DIR, "videos"),
    ):
        try:
            relative = path.resolve().relative_to(base.resolve())
            return f"{UPLOADS_URL_PREFIX}/{prefix}/{relative.as_posix()}"
        except ValueError:
            continue
    # Fallback: expose only the file name.
    return f"{UPLOADS_URL_PREFIX}/{path.name}"
