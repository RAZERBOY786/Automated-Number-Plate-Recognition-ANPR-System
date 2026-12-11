"""Validate a trained YOLO number-plate model and report real metrics.

Usage (run from the Backend folder):
    python scripts/validate.py
    python scripts/validate.py --model models/best.pt --split test
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Validate a YOLO number plate model.")
    parser.add_argument("--model", default=str(backend_dir / "models" / "best.pt"))
    parser.add_argument("--data", default=str(backend_dir / "datasets" / "anpr" / "data.yaml"))
    parser.add_argument("--split", default="val", choices=["val", "test", "train"])
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.45)
    args = parser.parse_args()

    model_path = Path(args.model)
    data_path = Path(args.data)
    if not model_path.exists():
        print(f"ERROR: model not found: {model_path}")
        print("Train one first: python scripts/train.py")
        raise SystemExit(1)
    if not data_path.exists():
        print(f"ERROR: data.yaml not found: {data_path}")
        print("Run: python scripts/prepare_dataset.py")
        raise SystemExit(1)

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics is not installed. Run: python -m pip install ultralytics")
        raise SystemExit(1)

    model = YOLO(str(model_path))
    metrics = model.val(
        data=str(data_path),
        split=args.split,
        imgsz=args.imgsz,
        batch=args.batch,
        conf=args.conf,
        iou=args.iou,
        plots=True,
    )

    print("=" * 60)
    print(f"VALIDATION RESULTS ({args.split} split)")
    print("=" * 60)
    try:
        print(f"Precision     : {float(metrics.box.mp):.4f}")
        print(f"Recall        : {float(metrics.box.mr):.4f}")
        print(f"mAP@50        : {float(metrics.box.map50):.4f}")
        print(f"mAP@50-95     : {float(metrics.box.map):.4f}")
    except Exception:
        results_dict = getattr(metrics, "results_dict", {})
        for key, value in results_dict.items():
            print(f"{key}: {value}")
    print("-" * 60)
    save_dir = getattr(metrics, "save_dir", None)
    if save_dir:
        print(f"Confusion matrix and plots: {save_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
