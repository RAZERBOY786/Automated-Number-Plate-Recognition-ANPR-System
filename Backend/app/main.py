"""ANPR FastAPI application entry point.

Run with:
    python -m uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    CORS_ORIGINS,
    UPLOAD_DIR,
    UPLOADS_URL_PREFIX,
    ensure_directories,
)
from app.database.database import init_db
from app.routes import analytics, history, model_status, recognition
from app.schemas.recognition import HealthResponse

logging.basicConfig(
    level=os.getenv("ANPR_LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("anpr")

DEBUG = os.getenv("ANPR_DEBUG", "false").lower() in {"1", "true", "yes"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Prepare directories, database and (optionally) models on startup."""
    ensure_directories()
    init_db()
    logger.info("ANPR backend started. Uploads: %s", UPLOAD_DIR)

    if os.getenv("ANPR_PRELOAD_MODEL", "false").lower() in {"1", "true", "yes"}:
        try:
            from app.services.detection import load_model

            load_model()
            logger.info("YOLO model preloaded")
        except Exception as exc:  # pragma: no cover
            logger.warning("Could not preload YOLO model: %s", exc)

    yield
    logger.info("ANPR backend shutting down")


app = FastAPI(
    title="ANPR Backend",
    description="Automated Number Plate Recognition REST API (YOLO + EasyOCR)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Make sure the directory exists before mounting StaticFiles.
ensure_directories()
app.mount(
    UPLOADS_URL_PREFIX,
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads",
)

app.include_router(recognition.router)
app.include_router(history.router)
app.include_router(analytics.router)
app.include_router(model_status.router)


@app.get("/", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    return HealthResponse(success=True, message="ANPR Backend is running")


@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
def api_health_check() -> HealthResponse:
    return HealthResponse(success=True, message="ANPR Backend is running")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all handler that never leaks stack traces in production."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    detail = str(exc) if DEBUG else "An internal server error occurred"
    return JSONResponse(
        status_code=500,
        content={"success": False, "detail": detail},
    )
