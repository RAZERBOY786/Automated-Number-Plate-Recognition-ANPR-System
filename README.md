# ANPR System

Automated Number Plate Recognition web app.

## Frontend
- React + Vite + Tailwind

### Run
```bash
npm.cmd install
npm.cmd run dev
```

Set API URL in `.env`:
```env
VITE_API_BASE_URL=http://localhost:8000
```

## Backend
- FastAPI (YOLO + EasyOCR)

### Run
```bash
cd Backend
python -m uvicorn app.main:app --reload
```

Backend default: `http://localhost:8000`
