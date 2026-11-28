import cv2
from pathlib import Path


def clamp_bbox(x1, y1, x2, y2, w, h, pad=0.03):
    bw, bh = x2 - x1, y2 - y1
    px, py = int(bw * pad), int(bh * pad)
    nx1 = max(0, x1 - px)
    ny1 = max(0, y1 - py)
    nx2 = min(w, x2 + px)
    ny2 = min(h, y2 + py)
    return nx1, ny1, nx2, ny2


def crop_plate(image_bgr, detection, pad=0.03):
    h, w = image_bgr.shape[:2]
    x1, y1, x2, y2 = clamp_bbox(detection.x1, detection.y1, detection.x2, detection.y2, w, h, pad=pad)
    crop = image_bgr[y1:y2, x1:x2].copy()
    return crop, (x1, y1, x2, y2)


def save_crop(crop, output_dir, stem, idx):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    path = Path(output_dir) / f"{stem}_plate_{idx}.jpg"
    cv2.imwrite(str(path), crop)
    return str(path)
