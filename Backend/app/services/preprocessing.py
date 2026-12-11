"""OpenCV preprocessing for cropped number plates.

Rather than applying every filter blindly, we generate a few sensible variants
and let the OCR step choose the most confident result. Character visibility is
preserved by using gentle filters and adaptive thresholding only where useful.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from app.utils.image_utils import to_grayscale


@dataclass
class PreprocessedVariant:
    name: str
    image: np.ndarray


def _resize_for_ocr(image: np.ndarray, min_height: int = 96) -> np.ndarray:
    """Upscale tiny plates so OCR has enough pixels to work with."""
    height, width = image.shape[:2]
    if height >= min_height:
        return image
    scale = min_height / float(height)
    new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_CUBIC)


def enhance_contrast(gray: np.ndarray) -> np.ndarray:
    """CLAHE contrast enhancement (gentle, avoids clipping characters)."""
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    return clahe.apply(gray)


def bilateral_denoise(gray: np.ndarray) -> np.ndarray:
    """Edge-preserving denoise that keeps character borders sharp."""
    return cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)


def gaussian_denoise(gray: np.ndarray) -> np.ndarray:
    return cv2.GaussianBlur(gray, (3, 3), 0)


def sharpen(gray: np.ndarray) -> np.ndarray:
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    return cv2.filter2D(gray, -1, kernel)


def adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    return cv2.adaptiveThreshold(
        gray,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=31,
        C=15,
    )


def otsu_threshold(gray: np.ndarray) -> np.ndarray:
    _, result = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return result


def preprocess_plate(image: np.ndarray) -> list[PreprocessedVariant]:
    """Return a small set of preprocessing variants for OCR.

    The first variant is the original (upscaled) colour image, which EasyOCR
    often handles best, followed by a few enhanced grayscale variants.
    """
    if image is None or image.size == 0:
        raise ValueError("Empty plate image passed to preprocessing")

    base = _resize_for_ocr(image)

    gray = to_grayscale(base)
    denoised = bilateral_denoise(gray)
    contrasted = enhance_contrast(denoised)

    variants: list[PreprocessedVariant] = [
        PreprocessedVariant(name="original", image=base),
        PreprocessedVariant(name="clahe", image=contrasted),
        PreprocessedVariant(
            name="gaussian_clahe", image=enhance_contrast(gaussian_denoise(gray))
        ),
        PreprocessedVariant(
            name="adaptive_threshold", image=adaptive_threshold(contrasted)
        ),
        PreprocessedVariant(
            name="sharpen_clahe", image=sharpen(contrasted)
        ),
        PreprocessedVariant(name="otsu_threshold", image=otsu_threshold(contrasted)),
    ]
    return variants


def best_variant_preview(variants: list[PreprocessedVariant]) -> Optional[np.ndarray]:
    """Return the first (original) variant, useful for saving a preview."""
    return variants[0].image if variants else None
