import cv2
import numpy as np


def to_grayscale(img):
    if len(img.shape) == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def denoise(img):
    gray = to_grayscale(img)
    return cv2.bilateralFilter(gray, 11, 17, 17)


def enhance_contrast(gray):
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def sharpen(gray):
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
    return cv2.filter2D(gray, -1, kernel)


def adaptive_threshold(gray):
    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15
    )


def morph_cleanup(binary):
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel, iterations=1)
    return closed


def enhance_plate(plate_bgr):
    """Return dict of enhancement stages for display/debug."""
    gray = to_grayscale(plate_bgr)
    den = denoise(plate_bgr)
    contrast = enhance_contrast(den)
    sharp = sharpen(contrast)
    thresh = adaptive_threshold(sharp)
    clean = morph_cleanup(thresh)
    return {
        "gray": gray,
        "denoised": den,
        "contrast": contrast,
        "sharpened": sharp,
        "threshold": thresh,
        "cleaned": clean,
        "ocr_ready": sharp,  # EasyOCR often works better on grayscale/sharpened than hard threshold
    }
