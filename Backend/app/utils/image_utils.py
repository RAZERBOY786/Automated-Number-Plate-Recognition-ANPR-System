"""Image helpers shared by services and routes."""

from __future__ import annotations

from typing import Optional

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError


class ImageValidationError(ValueError):
    """Raised when an uploaded file is not a valid/decodable image."""


def decode_image_bytes(data: bytes, max_dimension: Optional[int] = None) -> np.ndarray:
    """Decode raw bytes into a BGR ``numpy`` array.

    Raises ``ImageValidationError`` for empty/corrupted data.
    """
    if not data:
        raise ImageValidationError("Empty image file")

    # Verify with Pillow first (catches truncated/corrupt files reliably).
    try:
        import io

        with Image.open(io.BytesIO(data)) as pil_image:
            pil_image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError("File is not a valid or readable image") from exc

    buffer = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ImageValidationError("Unable to decode image")

    if max_dimension and max(image.shape[:2]) > max_dimension:
        image = resize_image(image, max_dimension)
    return image


def resize_image(image: np.ndarray, max_dimension: int) -> np.ndarray:
    """Downscale an image so its longest side is at most ``max_dimension``."""
    height, width = image.shape[:2]
    longest = max(height, width)
    if longest <= max_dimension:
        return image

    scale = max_dimension / float(longest)
    new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


def encode_image(image: np.ndarray, extension: str = ".jpg") -> bytes:
    """Encode a BGR image to bytes using the given extension."""
    ext = extension.lower()
    if ext in {".jpg", ".jpeg"}:
        params = [int(cv2.IMWRITE_JPEG_QUALITY), 92]
    elif ext == ".png":
        params = [int(cv2.IMWRITE_PNG_COMPRESSION), 3]
    else:
        params = []

    success, buffer = cv2.imencode(ext, image, params)
    if not success:
        raise ImageValidationError("Failed to encode image")
    return buffer.tobytes()


def crop_image(image: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
    """Crop ``image`` using a clipped (x1, y1, x2, y2) box."""
    height, width = image.shape[:2]
    x1, y1, x2, y2 = box
    x1 = max(0, min(int(x1), width - 1))
    y1 = max(0, min(int(y1), height - 1))
    x2 = max(x1 + 1, min(int(x2), width))
    y2 = max(y1 + 1, min(int(y2), height))
    return image[y1:y2, x1:x2].copy()


def to_grayscale(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
