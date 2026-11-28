"""Dataset preparation helper.

This script provides a starting point for converting annotations into YOLO format.
Adapt parsers to the specific dataset you download (CCPD, UFPR-ALPR, Indian datasets).
Do not assume all datasets share the same annotation format.
"""
import argparse
from pathlib import Path
import random
import shutil


def split_dataset(images_dir: Path, labels_dir: Path, out_dir: Path, train=0.8, val=0.1, seed=42):
    images = [p for p in images_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}]
    random.Random(seed).shuffle(images)
    n = len(images)
    n_train = int(n * train)
    n_val = int(n * val)
    splits = {
        "train": images[:n_train],
        "val": images[n_train:n_train + n_val],
        "test": images[n_train + n_val:],
    }
    for split, files in splits.items():
        (out_dir / split / "images").mkdir(parents=True, exist_ok=True)
        (out_dir / split / "labels").mkdir(parents=True, exist_ok=True)
        for img in files:
            shutil.copy2(img, out_dir / split / "images" / img.name)
            label = labels_dir / (img.stem + ".txt")
            if label.exists():
                shutil.copy2(label, out_dir / split / "labels" / label.name)
    print({k: len(v) for k, v in splits.items()})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True)
    parser.add_argument("--labels", required=True)
    parser.add_argument("--out", default="dataset")
    args = parser.parse_args()
    split_dataset(Path(args.images), Path(args.labels), Path(args.out))


if __name__ == "__main__":
    main()
