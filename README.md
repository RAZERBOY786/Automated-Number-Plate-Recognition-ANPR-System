# PlateVision – Intelligent Automated Number Plate Recognition (ANPR) System

PlateVision is a BCA final-year oriented ANPR prototype built with Flask, OpenCV, YOLO/EasyOCR integration hooks, and SQLite. It supports vehicle image upload, plate detection/cropping, enhancement, OCR, Indian registration validation, vehicle registration, verification, parking entry/exit, and reporting.

> **Important**: This is an academic prototype. It is **not** a certified toll, law-enforcement, or legal identity system. OCR recognition alone is not proof of ownership.

## What is implemented

- Flask web app with dashboard and module pages.
- SQLite schema for vehicles, parking sessions, recognition history, and parking rates.
- Image upload validation and processing pipeline.
- Vehicle detection via YOLO (Ultralytics) when weights/model are available.
- Plate detection via trained YOLO plate weights (`models/trained_weights/plate_best.pt`) with a **heuristic contour fallback** for MVP/demo when weights are missing.
- Plate cropping, deskew, enhancement (grayscale, denoise, CLAHE, sharpen, threshold, morphology).
- OCR via EasyOCR (lazy-loaded), with PaddleOCR/Tesseract hooks.
- Indian plate normalization, contextual correction, and pattern validation.
- Vehicle registration CRUD and verification.
- Parking entry/exit, duration, fee calculation, and duplicate active session prevention.
- Video frame-sampling MVP recognition.
- History, CSV report export, settings, and evaluation page (no fake metrics).

## Project structure

```text
platevision/
  app.py
  config.py
  requirements.txt
  database/
  detection/
  preprocessing/
  ocr/
  parking/
  video/
  evaluation/
  models/trained_weights/
  static/
  templates/
  uploads/
  outputs/
  dataset/
  docs/
  tests/
```

## Setup (Windows / VS Code)

```powershell
cd "C:\Users\MD Sahil Johan Islam\OneDrive\Desktop\P1\react native toops\web site\automatic number plate recognition (anpr) system"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Model weights

- **Vehicle detection**: defaults to `yolov8n.pt` (Ultralytics may download on first use if configured).
- **Plate detection**: place your trained weight at `models/trained_weights/plate_best.pt`.
  - If missing, the app uses a contour-based fallback candidate detector for demo only. For real results, train YOLO on plate annotations.

## Datasets (use permitted/licensed data only)

| Dataset | Use | Notes |
|---|---|---|
| CCPD | Plate detection training | Chinese plates; not for Indian OCR validation. |
| UFPR-ALPR | Real-world detection/video evaluation | Brazilian plates; academic/non-commercial access rules apply. |
| OpenALPR-EU | Small benchmark/testing | European plates. |
| Indian plate datasets (Kaggle/etc.) | Indian OCR/validation/testing | Verify license and annotation quality. |

Do not mix country-specific formats without accounting for differences. Prevent data leakage by keeping same-vehicle/near-duplicate frames in the same split.

## Training (Google Colab recommended)

1. Prepare YOLO dataset in `dataset/` with `data.yaml`.
2. Train plate detector:

```bash
yolo detect train model=yolov8n.pt data=dataset/data.yaml epochs=50 imgsz=640
```

3. Copy best weight to `models/trained_weights/plate_best.pt`.

See `evaluation/train_plate_model_colab.md` for a starter Colab flow.

## Evaluation

Run real evaluations only after you have test data and weights:

```powershell
python evaluation/evaluate_detection.py --model models/trained_weights/plate_best.pt --data dataset/data.yaml
python evaluation/evaluate_ocr.py --csv dataset/test_ocr_labels.csv
```

The UI evaluation page intentionally does not display fabricated metrics.

## Security & privacy

- Uploads validated by extension/size; max 16 MB by default.
- SQLite queries use parameterized statements.
- Do not expose uploads publicly in production; add auth before deployment.
- Store only necessary personal data; provide deletion (implemented for vehicles).
- Use consented, legally obtained images.

## Known MVP limitations

- Contour fallback is not a replacement for trained plate detection.
- EasyOCR on CPU can be slow on first run/model download.
- Video processing is sampled/synchronous; production needs background jobs and tracking.
- Indian plate validation covers common patterns but not every special/legacy format.
- No authentication/roles yet; add before any real deployment.
