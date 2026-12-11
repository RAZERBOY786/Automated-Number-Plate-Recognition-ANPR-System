# Automated Number Plate Recognition (ANPR) System

A full-stack web application that detects vehicle number plates, extracts the
registration text with OCR, validates the result against Indian registration
formats, and stores every recognition in a searchable history with analytics.

The project combines a **React + Vite + Tailwind CSS** dashboard with a
**FastAPI** backend powered by **YOLOv8** (plate detection) and **EasyOCR**
(text extraction).

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)](https://vitejs.dev/)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-111F68)](https://docs.ultralytics.com/)
[![EasyOCR](https://img.shields.io/badge/EasyOCR-1.7-FF6F00)](https://github.com/JaidedAI/EasyOCR)
[![GitHub](https://img.shields.io/badge/GitHub-RAZERBOY786-181717?logo=github&logoColor=white)](https://github.com/RAZERBOY786)

> **Validation scope:** registration numbers are checked for **format only**.
> The system does **not** verify a plate against government/Vahan records.

---

## Table of Contents

- [Overview](#overview)
- [Screenshots](#screenshots)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [How It Works](#how-it-works)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
  - [1. Clone the repository](#1-clone-the-repository)
  - [2. Backend setup](#2-backend-setup)
  - [3. Frontend setup](#3-frontend-setup)
  - [4. Run both services](#4-run-both-services)
- [Dataset and Model](#dataset-and-model)
  - [Dataset layout](#dataset-layout)
  - [Prepare the dataset](#prepare-the-dataset)
  - [Train the detector](#train-the-detector)
  - [Validate and predict](#validate-and-predict)
- [Configuration](#configuration)
  - [Frontend environment](#frontend-environment)
  - [Backend environment](#backend-environment)
- [API Reference](#api-reference)
  - [Health](#health)
  - [Model status](#model-status)
  - [Image recognition](#image-recognition)
  - [Video recognition](#video-recognition)
  - [History](#history)
  - [Analytics](#analytics)
- [Recognition Status Values](#recognition-status-values)
- [Registration Validation](#registration-validation)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Acknowledgements](#acknowledgements)

---

## Overview

The ANPR system accepts an uploaded vehicle image and runs a complete pipeline:

1. The image is validated and downscaled if necessary.
2. A **YOLOv8** model detects number plate bounding boxes.
3. Each plate crop is enhanced with **OpenCV** preprocessing variants
   (grayscale, thresholding, upscaling).
4. **EasyOCR** extracts the text from the best crop.
5. The text is normalized and validated against Indian registration formats.
6. Every attempt is recorded in **SQLite** with confidence scores, bounding
   boxes, image paths and processing time.
7. The dashboard displays the plate, a bounding-box overlay, the plate crop,
   confidence values and the result status.
8. The **Analytics** page visualizes recognition volume, success rates, average
   OCR confidence and confidence distribution over time.

A REST API also exposes paginated history, CSV export, deletion and aggregate
analytics, and an OpenAPI/Swagger UI is available out of the box.

---

## Screenshots

| Recognition dashboard | Recognition result |
| --- | --- |
| ![Recognition dashboard](docs/screenshots/recognition.png) | ![Recognition result](docs/screenshots/recognition-result.png) |

| Analytics | API documentation |
| --- | --- |
| ![Analytics](docs/screenshots/analytics.png) | ![Swagger API docs](docs/screenshots/api-docs.png) |

> Screenshots were captured from the running application using a demo vehicle
> image and a temporary demo database. Your results will depend on the trained
> model and the uploaded image quality.

---

## Features

### Frontend dashboard

- **Upload and recognize** plates from JPG, JPEG, PNG and WEBP images (max 10 MB).
- **Drag and drop** or browse uploader with preview and validation.
- **Step-by-step progress** indicator for the recognition pipeline.
- **Bounding-box overlay** on the uploaded image showing the detected plate.
- **Plate crop preview** and extracted registration number in a monospace display.
- **Confidence and timing** for OCR, detection and total processing.
- **Copy, download plate crop, and export result as JSON.**
- **Status badges** for successful, review and failed recognitions.
- **Analytics dashboard** with stat cards, daily trend area chart and confidence
  distribution pie chart (Recharts).
- **Dark and light themes**, collapsible sidebar and responsive mobile layout.

### Backend API

- **YOLOv8 detection** with configurable confidence and IoU thresholds.
- **OpenCV preprocessing** with multiple variants before OCR.
- **EasyOCR** with allow-listed characters and confidence thresholds.
- **Indian registration validation**: standard state series, BH series and
  diplomatic series.
- **Multi-plate support**: one image can return several plates, grouped by a
  shared image group ID.
- **Video recognition** endpoint that samples frames and returns unique plates.
- **SQLite persistence** with SQLAlchemy, including bounding boxes and image paths.
- **History API**: pagination, search, status/date/source filters, sorting,
  CSV export, single-record fetch and deletion.
- **Analytics API**: totals, averages, daily/weekly/monthly aggregates and
  status distribution.
- **Graceful degradation**: the API starts without a trained model and returns
  a clear `503` until `models/best.pt` is available.
- **CORS** enabled for local Vite development origins.
- **Pytest suite** with mocked model/OCR, so tests run without weights or internet.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend UI | React 19, React Router 7, Tailwind CSS 3, Lucide icons |
| Charts | Recharts |
| HTTP client | Axios |
| Build tool | Vite 6 |
| Linting | oxlint |
| Backend framework | FastAPI, Uvicorn, Pydantic v2 |
| Detection | Ultralytics YOLOv8, PyTorch |
| Image processing | OpenCV (headless), Pillow, NumPy |
| OCR | EasyOCR |
| Database | SQLite with SQLAlchemy 2 |
| Testing | pytest, httpx, FastAPI TestClient |

---

## How It Works

```mermaid
flowchart LR
    A[User uploads image] --> B[React dashboard]
    B -->|multipart/form-data| C[FastAPI /api/recognize]
    C --> D[Validate file and size]
    D --> E[YOLOv8 plate detection]
    E --> F[Preprocess plate crops with OpenCV]
    F --> G[EasyOCR text extraction]
    G --> H[Normalize and validate Indian format]
    H --> I[Save record to SQLite]
    I --> J[Return JSON response]
    J --> B
    B --> K[Show plate, bbox, crop, confidence]
```

The React app talks to the backend through Axios at `VITE_API_BASE_URL`
(default `http://localhost:8000`). Uploaded images are stored under
`Backend/uploads/` and served statically at `/uploads/...`.

---

## Repository Structure

```text
Automated Number Plate Recognition (ANPR) System/
├── Backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, static uploads
│   │   ├── config.py               # central configuration (env-overridable)
│   │   ├── env_loader.py           # loads Backend/.env
│   │   ├── database/               # SQLAlchemy engine, session, models
│   │   ├── routes/                 # recognition, history, analytics, model status
│   │   ├── schemas/                # Pydantic request/response models
│   │   ├── services/               # detection, preprocessing, OCR, validation,
│   │   │                           # recognition pipeline, video processing
│   │   └── utils/                  # image and file helpers
│   ├── scripts/                    # inspect, prepare, train, validate, predict
│   ├── datasets/anpr/              # data.yaml + generated split lists
│   ├── tests/                      # pytest suite (model/OCR mocked)
│   ├── models/                     # best.pt goes here (not committed)
│   ├── Data/                       # local dataset (not committed)
│   ├── uploads/                    # runtime uploads (not committed)
│   ├── requirements.txt
│   └── README.md
├── src/
│   ├── pages/                      # Recognition, Analytics, NotFound
│   ├── components/                 # uploader, cards, badges, layout
│   ├── services/                   # API clients and response normalization
│   ├── context/                    # theme and toast providers
│   └── utils/                      # constants and helpers
├── public/                         # favicon and static assets
├── docs/screenshots/               # README screenshots
├── scripts/patch-rollup.cjs        # postinstall compatibility patch
├── index.html
├── package.json
├── vite.config.js
├── tailwind.config.js
├── postcss.config.js
└── README.md
```

---

## Prerequisites

- **Node.js 18+** and npm
- **Python 3.10+** (tested with Python 3.13)
- **Git**
- Internet access for the first EasyOCR model download
- Optional: NVIDIA GPU + CUDA for faster training and inference

CPU-only operation is fully supported.

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/RAZERBOY786/Automated-Number-Plate-Recognition-ANPR-System.git
cd "Automated-Number-Plate-Recognition-ANPR-System"
```

### 2. Backend setup

Windows PowerShell:

```powershell
cd Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If script execution is blocked:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

macOS/Linux:

```bash
cd Backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> Large assets are **not** included in this repository. Place the dataset in
> `Backend/Data` and the trained weights in `Backend/models/best.pt` (see
> [Dataset and Model](#dataset-and-model)).

### 3. Frontend setup

From the project root:

```bash
npm install
```

Create a `.env` file in the project root:

```env
VITE_API_BASE_URL=http://localhost:8000
```

> On Windows, if `npm install` fails while resolving Rollup, the included
> `postinstall` script (`scripts/patch-rollup.cjs`) and the
> `@rollup/wasm-node` override handle the native binary fallback. Simply run
> `npm install` again.

### 4. Run both services

Start the backend (from `Backend/` with the virtual environment active):

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Start the frontend (from the project root, in a second terminal):

```bash
npm run dev
```

Open:

- Frontend: <http://localhost:5173>
- API base: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>

Production build of the frontend:

```bash
npm run build
npm run preview
```

---

## Dataset and Model

The dataset and trained weights are intentionally excluded from Git because of
their size (the dataset is roughly 940 MB and `best.pt` is about 31 MB).

### Dataset layout

Expected structure under `Backend/Data`:

```text
Backend/Data/
├── train/
│   ├── images/   # .jpg
│   └── labels/   # .txt (YOLO format)
├── valid/
│   ├── images/
│   └── labels/
└── test/
    ├── images/
    └── labels/
```

Reference split sizes from the original dataset:

| Split | Images | Labels | Empty labels | Boxes | Classes |
| --- | --- | --- | --- | --- | --- |
| train | 21,173 | 21,173 | 28 | 22,028 | 1 (`class 0`) |
| valid | 2,046 | 2,046 | 3 | 2,132 | 1 (`class 0`) |
| test | 1,019 | 1,019 | 1 | 1,048 | 1 (`class 0`) |

- Annotations use **YOLO format**: `class x_center y_center width height`
  (normalized values).
- There is a single class, `0`, mapped to `number_plate`.
- The original train/valid/test split is preserved. If no `valid` folder is
  found, `prepare_dataset.py` creates a leak-free 90/10 split from `train` only.

### Prepare the dataset

Run from the `Backend` folder:

```powershell
python scripts\inspect_dataset.py
python scripts\prepare_dataset.py
```

`prepare_dataset.py` generates `Backend/datasets/anpr/data.yaml` plus
`train.txt`, `val.txt` and `test.txt` split files without modifying or moving
the original dataset.

### Train the detector

```powershell
# CPU-friendly quick run on a subset
python scripts\train.py --epochs 30 --batch 8 --imgsz 640 --fraction 0.1

# Full run (GPU recommended)
python scripts\train.py --epochs 100 --batch 16 --imgsz 640 --device 0
```

Training outputs (curves, confusion matrix, `results.csv`, checkpoints) go to
`Backend/runs/anpr/train/`. The best weights are copied automatically to
`Backend/models/best.pt`.

If `Backend/models/best.pt` already exists, training is skipped unless you pass
`--force`.

Useful options:

| Flag | Default | Description |
| --- | --- | --- |
| `--data` | `datasets/anpr/data.yaml` | Dataset configuration |
| `--model` | `yolov8n.pt` | Pretrained weights or YAML |
| `--epochs` | `50` | Number of epochs |
| `--imgsz` | `640` | Training image size |
| `--batch` | `8` | Batch size |
| `--device` | auto (`cpu` or `0`) | Training device |
| `--fraction` | `1.0` | Fraction of the dataset to use |
| `--patience` | `20` | Early-stopping patience |
| `--force` | off | Retrain even if `best.pt` exists |

> Training metrics are read directly from the Ultralytics results. Nothing is
> fabricated. Full-dataset CPU training is slow, so use `--fraction` for quick
> experiments.

### Validate and predict

```powershell
# Evaluate on the test split
python scripts\validate.py --split test

# Run detection on a single image or folder
python scripts\predict.py --source "C:\path\to\image.jpg" --crop
```

---

## Configuration

### Frontend environment

Create `.env` in the project root:

```env
VITE_API_BASE_URL=http://localhost:8000
```

`VITE_API_BASE_URL` is the only frontend variable. If omitted, the app defaults
to `http://localhost:8000`.

### Backend environment

Copy `Backend/.env.example` to `Backend/.env` and edit as needed. Every value is
optional.

| Variable | Default | Description |
| --- | --- | --- |
| `ANPR_DATASET_DIR` | `Backend/Data` | Dataset directory |
| `ANPR_MODEL_PATH` | `Backend/models/best.pt` | YOLO weights path |
| `ANPR_UPLOAD_DIR` | `Backend/uploads` | Uploaded file storage |
| `ANPR_DB_PATH` | `Backend/anpr.db` | SQLite database file |
| `ANPR_DB_URL` | `sqlite:///.../anpr.db` | SQLAlchemy database URL |
| `ANPR_DEVICE` | auto | `cpu`, `cuda` or GPU index |
| `ANPR_DETECTION_CONF` | `0.25` | Detection confidence threshold |
| `ANPR_DETECTION_IOU` | `0.45` | NMS IoU threshold |
| `ANPR_YOLO_IMGSZ` | `640` | Inference image size |
| `ANPR_MAX_IMAGE_DIM` | `1600` | Downscale limit before inference |
| `ANPR_OCR_LANGUAGES` | `en` | Comma-separated EasyOCR languages |
| `ANPR_OCR_GPU` | `false` | Use GPU for EasyOCR |
| `ANPR_OCR_LOW_CONF` | `0.55` | Low-confidence review threshold |
| `ANPR_OCR_MIN_CONF` | `0.10` | Minimum accepted OCR confidence |
| `ANPR_MAX_UPLOAD_MB` | `10` | Maximum upload size in MB |
| `ANPR_CORS_ORIGINS` | Vite origins | Comma-separated allowed origins |
| `ANPR_VIDEO_FRAME_INTERVAL` | `0.5` | Seconds between sampled video frames |
| `ANPR_VIDEO_MAX_FRAMES` | `120` | Maximum frames processed per video |
| `ANPR_DEBUG` | `false` | Include exception details in 500 responses |
| `ANPR_LOG_LEVEL` | `INFO` | Python logging level |
| `ANPR_PRELOAD_MODEL` | `false` | Load YOLO at startup |

Configuration lives in [`Backend/app/config.py`](Backend/app/config.py).

---

## API Reference

Base URL: `http://localhost:8000`

### Health

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Health check |
| `GET` | `/api/health` | Health check alias |

```json
{ "success": true, "message": "ANPR Backend is running" }
```

### Model status

`GET /api/model/status?preload=true`

Reports whether the YOLO model and OCR engine are available and loaded. Passing
`preload=true` loads the YOLO model on demand.

```json
{
  "success": true,
  "model_loaded": true,
  "model_available": true,
  "model_name": "best.pt",
  "device": "cpu",
  "ocr_engine": "EasyOCR",
  "ocr_loaded": false,
  "ocr_languages": ["en"],
  "ocr_gpu": false,
  "detection_confidence_threshold": 0.25,
  "detection_iou_threshold": 0.45,
  "error": null
}
```

### Image recognition

`POST /api/recognize`

Send `multipart/form-data` with the field name `file`. Accepted image types:
`.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`, `.tif`, `.tiff` (max 10 MB by default).

Response example:

```json
{
  "success": true,
  "total_plates_detected": 1,
  "processing_time": 2.75,
  "original_image": "/uploads/original/img_20261211_095633_824165968c.jpg",
  "image_group_id": "e0ed293bea9747079777f7f796f1763c",
  "message": "Detected 1 number plate(s)",
  "results": [
    {
      "registration_number": "WB06AB1234",
      "raw_text": "WB 06 AB 1234",
      "detection_confidence": 0.8544,
      "ocr_confidence": 0.9829,
      "is_valid": true,
      "validation_status": "valid",
      "validation_message": "Valid registration format",
      "matched_format": "standard",
      "is_low_confidence": false,
      "status": "success",
      "processing_time": 2.64,
      "bounding_box": { "x1": 280, "y1": 445, "x2": 850, "y2": 595 },
      "original_image": "/uploads/original/img_20261211_095633_824165968c.jpg",
      "plate_image": "/uploads/processed/plate_20261211_095635_7be424b24b.jpg"
    }
  ]
}
```

Common error responses:

| Status | Meaning |
| --- | --- |
| `400` | Empty upload, invalid image or missing filename |
| `413` | File exceeds the configured maximum size |
| `415` | Unsupported file extension |
| `503` | Model or OCR engine not available |

### Video recognition

`POST /api/recognize/video`

Send `multipart/form-data` with `file`. Optional query parameters:

| Parameter | Default | Description |
| --- | --- | --- |
| `frame_interval` | `0.5` | Seconds between sampled frames (0-10) |
| `max_frames` | `120` | Maximum frames processed (1-600) |

Accepted video types: `.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`. Returns unique
registration numbers detected across sampled frames.

### History

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/history` | Paginated, searchable history |
| `GET` | `/api/history/export` | Download filtered history as CSV |
| `GET` | `/api/history/{id}` | Fetch one record |
| `DELETE` | `/api/history/{id}` | Delete one record |

Query parameters for `/api/history`:

| Parameter | Default | Description |
| --- | --- | --- |
| `page` | `1` | Page number |
| `page_size` | `20` | Items per page (1-100) |
| `search` | none | Match registration number or raw OCR text |
| `status` | none | `success`, `review`, `failed`, `no_plate` |
| `date_from` | none | ISO datetime lower bound |
| `date_to` | none | ISO datetime upper bound |
| `source_type` | none | `image` or `video` |
| `sort` | `desc` | `asc` or `desc` by creation time |

The CSV export accepts the same filters (`search`, `status`, `date_from`,
`date_to`, `source_type`).

### Analytics

`GET /api/analytics`

Returns aggregate statistics and time-series breakdowns:

```json
{
  "total_images_processed": 9,
  "total_plates_detected": 9,
  "successful_recognitions": 4,
  "failed_recognitions": 4,
  "review_required": 1,
  "average_ocr_confidence": 0.7822,
  "average_detection_confidence": 0.8544,
  "daily": [
    {
      "date": "2026-12-11",
      "total": 9,
      "successful": 4,
      "failed": 4,
      "plates_detected": 9,
      "average_ocr_confidence": 0.7822
    }
  ],
  "weekly": [{ "period": "2026-W50", "total": 9, "successful": 4, "failed": 4 }],
  "monthly": [{ "period": "2026-12", "total": 9, "successful": 4, "failed": 4 }],
  "status_distribution": [
    { "status": "success", "count": 4 },
    { "status": "failed", "count": 4 },
    { "status": "review", "count": 1 }
  ]
}
```

An interactive OpenAPI specification is always available at `/docs` and
`/redoc` while the backend is running.

---

## Recognition Status Values

| Status | Meaning |
| --- | --- |
| `success` | A plate was detected, OCR text matched a known valid format |
| `review` | Text was extracted but is uncertain (unknown format or low confidence) |
| `failed` | A plate was detected but validation or OCR failed |
| `no_plate` | No number plate was detected in the image |

The frontend maps these to badges and displays validation messages so a user can
manually review uncertain results.

---

## Registration Validation

Validation is performed in `Backend/app/services/validation.py` and supports:

- **Standard state series** - e.g. `WB06AB1234`, `DL8CAF5030`, `MH12DE1433`
  (`^[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{4}$`), with a known state/UT code check.
- **Bharat (BH) series** - e.g. `22BH1234AB`.
- **Diplomatic / consular series** - e.g. `22CD1234`.
- **Uncertain results** - plausible-length alphanumeric text that does not match
  a known pattern, or low-confidence OCR, is marked `review`.
- **Normalization** - uppercase, remove all non-alphanumeric characters.

State codes include all Indian states and union territories, plus historical
codes such as `DD`, `DN` and `OR`.

> This is **format validation only**. A valid-looking number does not prove the
> vehicle or registration exists.

---

## Database Schema

SQLite table `recognition_history` (created automatically):

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `image_group_id` | string | Groups multiple plates from one upload |
| `registration_number` | string | Normalized plate, indexed |
| `raw_ocr_text` | text | Raw OCR output |
| `detection_confidence` | float | YOLO confidence |
| `ocr_confidence` | float | OCR confidence |
| `is_valid` | boolean | Format validation result |
| `status` | string | `success`, `review`, `failed`, `no_plate` |
| `validation_message` | text | Human-readable validation reason |
| `processing_time` | float | Seconds |
| `original_image_path` | string | Static URL of uploaded image |
| `plate_image_path` | string | Static URL of plate crop |
| `bounding_box` | text | JSON `{x1, y1, x2, y2}` |
| `source_type` | string | `image` or `video` |
| `created_at` | datetime | UTC timestamp, indexed |

The database file (`Backend/anpr.db`) and uploaded images are runtime artifacts
and are excluded from version control.

---

## Testing

Run the backend test suite from the `Backend` folder:

```bash
python -m pytest -q
```

The tests use FastAPI's `TestClient` and mock the YOLO/EasyOCR engines, so no
trained weights or internet connection are required. Coverage includes:

- health endpoints
- upload validation (empty, too large, unsupported types)
- detection and OCR parsing
- registration validation
- database insertion and history retrieval
- filters, deletion and CSV export
- analytics aggregation
- the "no plate detected" case

To verify the real model, use the validation and prediction scripts described in
[Dataset and Model](#dataset-and-model), then start the API and upload a real
vehicle photo via Swagger UI.

Frontend lint:

```bash
npm run lint
```

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Recognition returns `503 Model not available` | Place trained weights at `Backend/models/best.pt` |
| Frontend shows network errors | Ensure the backend runs on port `8000` and `VITE_API_BASE_URL` matches |
| CORS errors | Add your frontend origin to `ANPR_CORS_ORIGINS` |
| EasyOCR fails on first recognition | First run downloads the English model; check internet access |
| `Activate.ps1` is blocked | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `npm install` Rollup errors on Windows | Re-run `npm install`; the WASM fallback patch is applied on postinstall |
| Upload rejected with `413` | Increase `ANPR_MAX_UPLOAD_MB` or upload a smaller file |
| Slow CPU inference | Lower `ANPR_MAX_IMAGE_DIM` / `ANPR_YOLO_IMGSZ`, or use a GPU |
| Training is extremely slow on CPU | Use `--fraction 0.1` for experiments and train the final model on a GPU |

---

## Limitations

- Format validation only; no government/Vahan database lookup.
- OCR accuracy depends heavily on image quality, angle, lighting and plate
  condition.
- The YOLO model only detects a single `number_plate` class.
- Video recognition samples frames and deduplicates results; it does not track
  vehicles across frames.
- Full-dataset CPU training is slow. A GPU is recommended for the final model.
- The dashboard currently exposes Recognition and Analytics. History, CSV export
  and video recognition are available through the REST API and Swagger UI.

---

## Roadmap

- History page in the dashboard with search, filters and CSV download.
- Video upload UI with per-frame results.
- User authentication and role-based access.
- Pagination and bulk-delete actions in the UI.
- Docker Compose setup for one-command deployment.
- Model versioning and active-learning feedback loop.

---

## Acknowledgements

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) for plate detection
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) for text extraction
- [FastAPI](https://fastapi.tiangolo.com/) and [SQLAlchemy](https://www.sqlalchemy.org/)
- [React](https://react.dev/), [Vite](https://vitejs.dev/), [Tailwind CSS](https://tailwindcss.com/)
- [Recharts](https://recharts.org/) and [Lucide](https://lucide.dev/) for the UI

---

If you find this project useful, consider giving it a star on
[GitHub](https://github.com/RAZERBOY786/Automated-Number-Plate-Recognition-ANPR-System).
