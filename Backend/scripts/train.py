"""Train a YOLO number-plate detector.

CPU-friendly defaults are used when no GPU is detected. On CPU, training on the
full dataset is slow, so ``--fraction`` lets you train on a subset.

Usage (run from the Backend folder):
    python scripts/train.py
    python scripts/train.py --epochs 30 --batch 8 --imgsz 640 --fraction 0.2
    python scripts/train.py --model yolov8s.pt --device 0

The best weights are copied to Backend/models/best.pt.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def default_device() -> str:
    try:
        import torch

        return "0" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Train a YOLO number plate model.")
    parser.add_argument("--data", default=str(backend_dir / "datasets" / "anpr" / "data.yaml"))
    parser.add_argument("--model", default="yolov8n.pt", help="Pretrained weights or .yaml")
    parser.add_argument("--no-pretrained", action="store_true", help="Build model from YAML instead of weights")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default=default_device(), help="'cpu', '0', '0,1' ...")
    parser.add_argument("--workers", type=int, default=0, help="Data loader workers (0 is safest on Windows)")
    parser.add_argument("--patience", type=int, default=20, help="Early stopping patience")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--fraction", type=float, default=1.0, help="Fraction of dataset to use (0-1)")
    parser.add_argument("--project", default=str(backend_dir / "runs" / "anpr"))
    parser.add_argument("--name", default="train")
    parser.add_argument("--force", action="store_true", help="Retrain even if models/best.pt exists")
    args = parser.parse_args()

    data_path = Path(args.data)
    if not data_path.exists():
        print(f"ERROR: data.yaml not found at {data_path}")
        print("Run: python scripts/prepare_dataset.py")
        raise SystemExit(1)

    final_model_path = backend_dir / "models" / "best.pt"
    if final_model_path.exists() and not args.force:
        print(f"Existing model found: {final_model_path}")
        print("It will be used by the API. Pass --force to retrain anyway.")
        return

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics is not installed.")
        print("Run: python -m pip install ultralytics")
        raise SystemExit(1)

    model_source = args.model
    if args.no_pretrained:
        model_source = "yolov8n.yaml"

    print("=" * 60)
    print("YOLO NUMBER PLATE TRAINING")
    print("=" * 60)
    print(f"Model      : {model_source}")
    print(f"Data       : {data_path}")
    print(f"Epochs     : {args.epochs}")
    print(f"Image size : {args.imgsz}")
    print(f"Batch      : {args.batch}")
    print(f"Device     : {args.device}")
    print(f"Fraction   : {args.fraction}")
    print("=" * 60)

    model = YOLO(model_source)

    results = model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=args.workers,
        patience=args.patience,
        seed=args.seed,
        fraction=max(0.01, min(1.0, args.fraction)),
        project=args.project,
        name=args.name,
        exist_ok=True,
        plots=True,
        val=True,
        cache=False,
        amp=str(args.device).lower() != "cpu",
    )

    save_dir = Path(getattr(results, "save_dir", Path(args.project) / args.name))
    best_weights = save_dir / "weights" / "best.pt"

    if best_weights.exists():
        final_model_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(best_weights, final_model_path)
        print("-" * 60)
        print(f"Best weights copied to: {final_model_path}")
    else:
        print(f"WARNING: best.pt not found under {save_dir / 'weights'}")

    # Print the final validation metrics (not fabricated - taken from results).
    metrics = getattr(results, "results_dict", None)
    if metrics:
        print("-" * 60)
        print("Final metrics:")
        for key, value in metrics.items():
            try:
                print(f"  {key}: {float(value):.4f}")
            except (TypeError, ValueError):
                print(f"  {key}: {value}")

    print("-" * 60)
    print(f"Training results (curves, confusion matrix): {save_dir}")
    print("Next: python scripts/validate.py")


if __name__ == "__main__":
    main()
