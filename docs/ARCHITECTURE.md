# PlateVision Architecture

## Overview

PlateVision is a modular Flask monolith for an academic ANPR workflow.

```text
Browser (Bootstrap UI)
        |
        v
Flask Routes (app.py)
        |
        +--> preprocessing/  image validation, enhancement, deskew
        +--> detection/      vehicle + plate detection, cropping
        +--> ocr/            text recognition, normalization, validation
        +--> database/       SQLite schema + repositories
        +--> parking/        (logic currently in repository/app; can be split)
        +--> evaluation/     detection/OCR metric scripts
```

## Request flow (image)

1. User uploads image via `/upload`.
2. `preprocessing.image_validation` checks extension/size.
3. File saved to `uploads/`.
4. `VehicleDetector` runs YOLO vehicle detection (if available).
5. `PlateDetector` runs YOLO plate detection or contour fallback.
6. `plate_cropper` crops plate regions; `perspective_correction` deskews.
7. `image_enhancement` produces OCR-ready image.
8. `OCRRecognizer` extracts text; `number_plate_validation` normalizes/validates.
9. Vehicle DB lookup determines registered/unregistered/low-confidence status.
10. Result and history stored in SQLite; outputs saved to `outputs/`.

## Data model

- **vehicles**: registered vehicle master data.
- **parking_sessions**: entry/exit, duration, fee, status.
- **recognition_history**: recognition events, confidence, status, source.
- **parking_settings**: hourly rates by vehicle type.

## Design decisions

- **SQLite** for simple local academic deployment.
- **Lazy model loading** to avoid startup cost/failure.
- **Graceful fallback** when plate model missing; clearly labeled as MVP heuristic.
- **No fake metrics** in evaluation UI.
- **Contextual OCR correction** only for plausible Indian formats; no blind global char replacement.

## Production hardening (future)

- Add authentication/RBAC.
- Move processing to background queue (Celery/RQ).
- Add tracking (ByteTrack/DeepSORT) for video.
- Store files outside web root with signed access.
- Add audit logs, backups, and migration tooling.
