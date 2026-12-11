"""Run the trained detector on images and save annotated/cropped results.

Usage (run from the Backend folder):
    python scripts/predict.py --source path\\to\\image.jpg
    python scripts/predict.py --source path\\to\\folder --save-dir runs/predict
    python scripts/predict.py --source image.jpg --crop
"""

from __future__ import annotations

import argparse
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def gather_images(source: Path) -> list[Path]:
    if source.is_file():
        return [source]
    if source.is_dir():
        return sorted(
            p for p in source.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
        )
    return []


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Predict number plates with YOLO.")
    parser.add_argument("--source", required=True, help="Image file or folder")
    parser.add_argument("--model", default=str(backend_dir / "models" / "best.pt"))
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.45)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--save-dir", default=str(backend_dir / "runs" / "predict"))
    parser.add_argument("--crop", action="store_true", help="Also save cropped plates")
    args = parser.parse_args()

    model_path = Path(args.model)
    if not model_path.exists():
        print(f"ERROR: model not found: {model_path}")
        print("Train one first: python scripts/train.py")
        raise SystemExit(1)

    source = Path(args.source).expanduser().resolve()
    images = gather_images(source)
    if not images:
        print(f"ERROR: no images found at {source}")
        raise SystemExit(1)

    try:
        import cv2
        from ultralytics import YOLO
    except ImportError as exc:
        print(f"ERROR: missing dependency ({exc}). Run: python -m pip install ultralytics opencv-python")
        raise SystemExit(1)

    model = YOLO(str(model_path))
    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    if args.crop:
        (save_dir / "plates").mkdir(parents=True, exist_ok=True)

    total_plates = 0
    for image_path in images:
        results = model.predict(
            source=str(image_path),
            conf=args.conf,
            iou=args.iou,
            imgsz=args.imgsz,
            verbose=False,
        )
        result = results[0]
        annotated = result.plot()
        output_path = save_dir / f"{image_path.stem}_pred.jpg"
        cv2.imwrite(str(output_path), annotated)

        boxes = result.boxes
        count = len(boxes) if boxes is not None else 0
        total_plates += count
        print(f"{image_path.name}: {count} plate(s) -> {output_path.name}")

        if boxes is None:
            continue
        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()
        for index, (coords, score) in enumerate(zip(xyxy, confs)):
            x1, y1, x2, y2 = (int(v) for v in coords)
            print(f"    [{index}] conf={float(score):.3f} bbox=({x1},{y1},{x2},{y2})")
            if args.crop:
                crop = result.orig_img[y1:y2, x1:x2]
                if crop.size:
                    crop_path = save_dir / "plates" / f"{image_path.stem}_plate{index}.jpg"
                    cv2.imwrite(str(crop_path), crop)

    print("-" * 60)
    print(f"Processed {len(images)} image(s), detected {total_plates} plate(s).")
    print(f"Results saved in: {save_dir}")


if __name__ == "__main__":
    main()
