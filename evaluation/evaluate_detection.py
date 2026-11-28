"""Evaluate YOLO plate detection model on a YOLO-format dataset.

Usage:
  python evaluation/evaluate_detection.py --model models/trained_weights/plate_best.pt --data dataset/data.yaml
"""
import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Path to trained YOLO .pt model")
    parser.add_argument("--data", required=True, help="Path to YOLO data.yaml")
    parser.add_argument("--imgsz", type=int, default=640)
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.model)
    metrics = model.val(data=args.data, imgsz=args.imgsz)
    # Ultralytics metrics object contains real evaluation results.
    print("mAP50:", getattr(metrics.box, "map50", None))
    print("mAP50-95:", getattr(metrics.box, "map", None))
    print("Precision:", getattr(metrics.box, "mp", None))
    print("Recall:", getattr(metrics.box, "mr", None))


if __name__ == "__main__":
    main()
