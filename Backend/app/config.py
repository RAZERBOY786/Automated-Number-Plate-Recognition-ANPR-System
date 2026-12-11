"""Central configuration for the ANPR backend.

All paths are resolved relative to the ``Backend`` folder so the project can be
moved around without breaking. Values can be overridden with environment
variables (see ``.env.example``).
"""

from __future__ import annotations

import os
from pathlib import Path

from app.env_loader import load_env_file

# Load Backend/.env (if present) before reading any values below.
load_env_file(Path(__file__).resolve().parents[1] / ".env")


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# config.py lives in Backend/app/config.py -> parents[1] is the Backend folder.
BASE_DIR: Path = Path(__file__).resolve().parents[1]

# The dataset already exists at Backend/Data and is never modified.
DATASET_DIR: Path = Path(os.getenv("ANPR_DATASET_DIR", str(BASE_DIR / "Data")))

MODELS_DIR: Path = Path(os.getenv("ANPR_MODELS_DIR", str(BASE_DIR / "models")))
MODEL_PATH: Path = Path(os.getenv("ANPR_MODEL_PATH", str(MODELS_DIR / "best.pt")))

UPLOAD_DIR: Path = Path(os.getenv("ANPR_UPLOAD_DIR", str(BASE_DIR / "uploads")))
ORIGINAL_DIR: Path = UPLOAD_DIR / "original"
PROCESSED_DIR: Path = UPLOAD_DIR / "processed"
VIDEO_DIR: Path = UPLOAD_DIR / "videos"

DATASETS_CONFIG_DIR: Path = Path(
    os.getenv("ANPR_DATASETS_CONFIG_DIR", str(BASE_DIR / "datasets"))
)
DATA_YAML_PATH: Path = Path(
    os.getenv("ANPR_DATA_YAML", str(DATASETS_CONFIG_DIR / "anpr" / "data.yaml"))
)

DB_PATH: Path = Path(os.getenv("ANPR_DB_PATH", str(BASE_DIR / "anpr.db")))
DB_URL: str = os.getenv("ANPR_DB_URL", f"sqlite:///{DB_PATH.as_posix()}")


# ---------------------------------------------------------------------------
# Model / inference settings
# ---------------------------------------------------------------------------
def _default_device() -> str:
    """Use the GPU only when it is actually available, otherwise CPU."""
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:  # torch not installed -> safest default
        return "cpu"


DEVICE: str = os.getenv("ANPR_DEVICE", _default_device())

DETECTION_CONFIDENCE: float = float(os.getenv("ANPR_DETECTION_CONF", "0.25"))
DETECTION_IOU: float = float(os.getenv("ANPR_DETECTION_IOU", "0.45"))

# If a YOLO model cannot be found we still let the API start, but detection
# requests will return a clear "model not available" error.
YOLO_IMAGE_SIZE: int = int(os.getenv("ANPR_YOLO_IMGSZ", "640"))

# Large images are downscaled before inference to keep CPU inference sane.
MAX_IMAGE_DIMENSION: int = int(os.getenv("ANPR_MAX_IMAGE_DIM", "1600"))

# ---------------------------------------------------------------------------
# OCR settings
# ---------------------------------------------------------------------------
OCR_LANGUAGES: list[str] = os.getenv("ANPR_OCR_LANGUAGES", "en").split(",")
OCR_USE_GPU: bool = os.getenv("ANPR_OCR_GPU", "false").lower() in {"1", "true", "yes"}
OCR_LOW_CONFIDENCE: float = float(os.getenv("ANPR_OCR_LOW_CONF", "0.55"))
OCR_MIN_CONFIDENCE: float = float(os.getenv("ANPR_OCR_MIN_CONF", "0.10"))
OCR_ALLOWLIST: str = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
)
OCR_MAGNIFICATION: float = float(os.getenv("ANPR_OCR_MAG", "1.5"))

# ---------------------------------------------------------------------------
# Upload / API settings
# ---------------------------------------------------------------------------
MAX_UPLOAD_SIZE: int = int(os.getenv("ANPR_MAX_UPLOAD_MB", "10")) * 1024 * 1024

ALLOWED_IMAGE_EXTENSIONS: set[str] = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp",
    ".tif",
    ".tiff",
}
ALLOWED_VIDEO_EXTENSIONS: set[str] = {".mp4", ".avi", ".mov", ".mkv", ".webm"}

CORS_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv(
        "ANPR_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    ).split(",")
    if origin.strip()
]

# Public mount point used by FastAPI StaticFiles.
UPLOADS_URL_PREFIX: str = "/uploads"

# Number of frames sampled per second for video recognition.
VIDEO_FRAME_INTERVAL_SECONDS: float = float(
    os.getenv("ANPR_VIDEO_FRAME_INTERVAL", "0.5")
)
VIDEO_MAX_FRAMES: int = int(os.getenv("ANPR_VIDEO_MAX_FRAMES", "120"))


def ensure_directories() -> None:
    """Create runtime directories if they do not exist yet."""
    for directory in (
        MODELS_DIR,
        ORIGINAL_DIR,
        PROCESSED_DIR,
        VIDEO_DIR,
        DATASETS_CONFIG_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
