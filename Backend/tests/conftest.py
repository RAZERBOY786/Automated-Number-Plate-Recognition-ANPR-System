"""Pytest configuration.

Environment variables are set BEFORE importing the app so the tests use an
isolated temporary database and upload directory instead of real project files.
Model/OCR engines are never loaded automatically; individual tests inject mocks.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import numpy as np
import pytest

_TMP = Path(__file__).resolve().parent / "_tmp"
if _TMP.exists():
    shutil.rmtree(_TMP, ignore_errors=True)
(_TMP / "uploads").mkdir(parents=True, exist_ok=True)

os.environ["ANPR_DB_URL"] = f"sqlite:///{(_TMP / 'test_anpr.db').as_posix()}"
os.environ["ANPR_UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["ANPR_MODELS_DIR"] = str(_TMP)
os.environ["ANPR_MODEL_PATH"] = str(_TMP / "missing_best.pt")
os.environ["ANPR_DATASETS_CONFIG_DIR"] = str(_TMP)
os.environ["ANPR_DEBUG"] = "true"
os.environ["ANPR_DEVICE"] = "cpu"
os.environ["ANPR_OCR_GPU"] = "false"


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_database():
    """Give every test a fresh database."""
    from app.database.database import Base, engine, init_db

    Base.metadata.drop_all(bind=engine)
    init_db()
    yield


@pytest.fixture
def sample_image_bytes() -> bytes:
    """A small valid JPEG image encoded in memory."""
    import cv2

    image = np.full((240, 320, 3), 200, dtype=np.uint8)
    # Draw a fake plate-like rectangle.
    cv2.rectangle(image, (60, 140), (260, 200), (20, 20, 20), 2)
    ok, buffer = cv2.imencode(".jpg", image)
    assert ok
    return buffer.tobytes()
