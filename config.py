import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
MODEL_DIR = BASE_DIR / "models" / "trained_weights"

for _d in (INSTANCE_DIR, UPLOAD_DIR, OUTPUT_DIR, MODEL_DIR):
    _d.mkdir(parents=True, exist_ok=True)

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-platevision-secret-change-me")
    DATABASE_PATH = str(INSTANCE_DIR / "platevision.db")
    UPLOAD_FOLDER = str(UPLOAD_DIR)
    OUTPUT_FOLDER = str(OUTPUT_DIR)
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "bmp"}
    ALLOWED_VIDEO_EXTENSIONS = {"mp4", "avi", "mov", "mkv"}
    VEHICLE_MODEL_PATH = os.environ.get("VEHICLE_MODEL_PATH", str(MODEL_DIR / "yolov8n.pt"))
    PLATE_MODEL_PATH = os.environ.get("PLATE_MODEL_PATH", str(MODEL_DIR / "plate_best.pt"))
    OCR_ENGINE = os.environ.get("OCR_ENGINE", "easyocr")  # easyocr | paddleocr | tesseract
    OCR_LANGS = ["en"]
    DEFAULT_HOURLY_RATES = {
        "Car": 50.0,
        "Motorcycle": 20.0,
        "Bus": 80.0,
        "Truck": 100.0,
        "Other": 40.0,
    }
