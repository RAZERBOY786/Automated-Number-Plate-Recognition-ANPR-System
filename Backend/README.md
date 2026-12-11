# ANPR Backend — Automated Number Plate Recognition

Python backend for an ANPR system: **YOLO** plate detection, **OpenCV**
preprocessing, **EasyOCR** text extraction, Indian registration validation,
**SQLite** history and a **FastAPI** REST API (React + Vite friendly).

> Format validation only. The system does **not** verify a vehicle against
> government/Vahan records.

---

## 1. Dataset (already in the project — untouched)

The existing dataset is at `Backend/Data` and is **never moved or modified**:

| Split | Images | Labels | Empty labels | Boxes | Classes |
|-------|--------|--------|--------------|-------|---------|
| train | 21,173 | 21,173 | 28 | 22,028 | 1 (`class 0`) |
| valid | 2,046  | 2,046  | 3 | 2,132 | 1 (`class 0`) |
| test  | 1,019  | 1,019  | 1 | 1,048 | 1 (`class 0`) |

- Annotation format: **YOLO** (`class x_center y_center width height`, normalised).
- Image format: `.jpg` (total 24,238 images / 25,208 boxes).
- Single class (`0`), treated as `number_plate`.
- The dataset already provides train/valid/test splits; `prepare_dataset.py`
  reuses them (and falls back to a leak-free 90/10 split from `train` only if
  no `valid` folder exists).

Re-scan the dataset at any time:

```powershell
cd "C:\Users\Sahil\Desktop\s pro\Automated Number Plate Recognition (ANPR) System\Backend"
python scripts\inspect_dataset.py
```

---

## 2. Project structure

```
Backend/
├── app/
│   ├── main.py                 # FastAPI app, CORS, static uploads
│   ├── config.py               # all settings (env-overridable)
│   ├── env_loader.py
│   ├── routes/                 # recognition, history, analytics, model_status
│   ├── services/               # detection, preprocessing, ocr, validation,
│   │                           # recognition, video
│   ├── database/               # database.py, models.py
│   ├── schemas/                # Pydantic response models
│   └── utils/                  # image_utils, file_utils
├── scripts/                    # inspect, prepare, train, validate, predict
├── datasets/anpr/              # generated data.yaml + split lists
├── models/                     # best.pt (after training)
├── uploads/                    # original/ processed/ videos/
├── tests/                      # pytest suite (model/OCR mocked)
├── anpr.db                     # created automatically
├── Data/                       # YOUR existing dataset (do not edit)
├── requirements.txt
├── .env.example
└── README.md
```

---

## 3. Install (Windows PowerShell)

```powershell
cd "C:\Users\Sahil\Desktop\s pro\Automated Number Plate Recognition (ANPR) System\Backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> CPU-only is fine. EasyOCR downloads its English model on first use (needs
> internet once). If `Activate.ps1` is blocked, run:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Optional config: copy `.env.example` to `.env` and edit values.

---

## 4. Prepare the dataset and train

```powershell
# 1) Inspect the existing dataset
python scripts\inspect_dataset.py

# 2) Create data.yaml + leak-free train/val/test lists
python scripts\prepare_dataset.py

# 3a) CPU-friendly quick run (subset)
python scripts\train.py --epochs 30 --batch 8 --imgsz 640 --fraction 0.1

# 3b) Full run (use a GPU if available)
python scripts\train.py --epochs 100 --batch 16 --imgsz 640 --device 0
```

Training writes results to `runs/anpr/train/` (curves, confusion matrix,
`results.csv`) and copies the best weights to `Backend/models/best.pt`.
If `models/best.pt` already exists, training is skipped unless you pass `--force`.

Evaluate the trained model:

```powershell
python scripts\validate.py --split test
```

Run detection only on an image/folder:

```powershell
python scripts\predict.py --source "C:\path\to\image.jpg" --crop
```

> Training is honest: metrics are read from Ultralytics results, nothing is
> fabricated. Full-dataset CPU training is slow — use `--fraction` for
> experiments, then train longer on a GPU for the final model.

---

## 5. Run the API

```powershell
cd "C:\Users\Sahil\Desktop\s pro\Automated Number Plate Recognition (ANPR) System\Backend"
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Uploaded images served at `http://localhost:8000/uploads/...`

The API starts even without a trained model; recognition then returns **503**
with a clear message until `models/best.pt` exists.

---

## 6. API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| GET | `/api/health` | Health check alias |
| GET | `/api/model/status` | Model + OCR status (`?preload=true` loads YOLO) |
| POST | `/api/recognize` | Recognize plates in an image (multipart `file`) |
| POST | `/api/recognize/video` | Sample a video and return unique plates |
| GET | `/api/history` | Paginated history (search/status/date/sort/source) |
| GET | `/api/history/export` | Download CSV |
| GET | `/api/history/{id}` | Single record |
| DELETE | `/api/history/{id}` | Delete a record |
| GET | `/api/analytics` | Totals, averages, daily/weekly/monthly stats |

Recognition response (real values, example shape):

```json
{
  "success": true,
  "total_plates_detected": 1,
  "processing_time": 1.85,
  "results": [
    {
      "registration_number": "WB06AB1234",
      "raw_text": "WB 06 AB 1234",
      "detection_confidence": 0.96,
      "ocr_confidence": 0.94,
      "is_valid": true,
      "validation_status": "valid",
      "status": "success",
      "bounding_box": {"x1": 120, "y1": 180, "x2": 350, "y2": 250},
      "original_image": "/uploads/original/img_...jpg",
      "plate_image": "/uploads/processed/plate_...jpg"
    }
  ]
}
```

Status values: `success`, `review` (uncertain / low confidence), `failed`,
`no_plate`.

---

## 7. React + Vite integration

- Base URL: `http://localhost:8000`
- CORS allows `http://localhost:5173` (and `127.0.0.1:5173`, `:3000`).
- Send images as `multipart/form-data` with field name `file`.
- Image paths are relative (`/uploads/...`); build full URLs with
  `${import.meta.env.VITE_API_URL}${result.plate_image}`.

Axios example:

```js
const form = new FormData();
form.append("file", file);
const { data } = await axios.post("http://localhost:8000/api/recognize", form, {
  headers: { "Content-Type": "multipart/form-data" },
});
```

---

## 8. Tests

```powershell
python -m pytest -q
```

Tests use FastAPI `TestClient` and mock YOLO/EasyOCR, so they run without
trained weights or internet. They cover health, uploads, invalid files,
detection, OCR parsing, validation, DB insert, history, deletion, analytics,
CSV export and the "no plate" case.

To test the **real** trained model:

```powershell
python scripts\validate.py --split test
python scripts\predict.py --source "C:\path\to\real_vehicle.jpg" --crop
```

Then start the API and POST a real image to `/api/recognize` via Swagger.

---

## 9. Configuration highlights

All settings live in `app/config.py` and can be overridden via `.env`
(see `.env.example`): dataset path, model path, device, confidence/IoU
thresholds, OCR languages/GPU, max upload size (default **10 MB**), CORS
origins, video sampling and more.

---

## 10. Notes and limits

- Model and OCR are loaded **once** per process and cached (CPU-friendly).
- Large images are downscaled before inference for speed.
- Format validation does not prove a registration exists.
- Full-dataset CPU training is slow; use `--fraction` to experiment.
- Never commit `.env`, `anpr.db`, trained weights or uploaded images.
