"""Prepare a YOLO dataset configuration from the existing dataset.

This script does NOT modify or move the original dataset. It validates the
existing YOLO labels and writes:

    Backend/datasets/anpr/data.yaml
    Backend/datasets/anpr/train.txt
    Backend/datasets/anpr/val.txt
    Backend/datasets/anpr/test.txt

The text files contain absolute image paths. Training/validation are split from
the original ``train`` folder and are guaranteed to be disjoint (no leakage).
The original ``test`` folder is kept as the held-out test set.

Usage (run from the Backend folder):
    python scripts/prepare_dataset.py
    python scripts/prepare_dataset.py --val-ratio 0.15
    python scripts/prepare_dataset.py --max-per-split 3000   # quick experiments
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def has_images_folder(path: Path) -> bool:
    return (path / "images").is_dir()


def valid_label_file(label_path: Path) -> tuple[bool, int, int]:
    """Return (has_valid_box, valid_boxes, invalid_boxes) for a YOLO label."""
    if not label_path.exists():
        return False, 0, 0
    valid = 0
    invalid = 0
    for line in label_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 5:
            invalid += 1
            continue
        try:
            int(float(parts[0]))
            x, y, w, h = (float(v) for v in parts[1:])
        except ValueError:
            invalid += 1
            continue
        if 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0 and 0.0 < w <= 1.0 and 0.0 < h <= 1.0:
            valid += 1
        else:
            invalid += 1
    return (valid > 0), valid, invalid


def collect_split(split_dir: Path) -> tuple[list[Path], dict]:
    """Collect images with valid/existing YOLO labels from a split folder."""
    images_dir = split_dir / "images"
    labels_dir = split_dir / "labels"

    images = sorted(
        p for p in images_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
    )
    kept: list[Path] = []
    missing = 0
    empty = 0
    invalid_boxes = 0
    invalid_images = 0

    for image_path in images:
        label_path = labels_dir / f"{image_path.stem}.txt"
        if not label_path.exists():
            missing += 1
            continue
        label_text = label_path.read_text(encoding="utf-8", errors="ignore").strip()
        if not label_text:
            empty += 1
            # Empty labels are valid background images; keep them.
            kept.append(image_path)
            continue
        is_valid, _valid_count, bad_count = valid_label_file(label_path)
        if not is_valid:
            invalid_images += 1
            continue
        invalid_boxes += bad_count
        kept.append(image_path)

    stats = {
        "total_images": len(images),
        "kept": len(kept),
        "missing_labels": missing,
        "empty_labels": empty,
        "invalid_images": invalid_images,
        "invalid_boxes": invalid_boxes,
    }
    return kept, stats


def detect_classes(split_dirs: list[Path]) -> list[str]:
    """Detect the number of classes present in YOLO labels."""
    class_ids: set[int] = set()
    for split_dir in split_dirs:
        labels_dir = split_dir / "labels"
        if not labels_dir.is_dir():
            continue
        for label in labels_dir.glob("*.txt"):
            for line in label.read_text(encoding="utf-8", errors="ignore").splitlines():
                parts = line.split()
                if parts:
                    try:
                        class_ids.add(int(float(parts[0])))
                    except ValueError:
                        continue
    if not class_ids:
        return ["number_plate"]
    count = max(class_ids) + 1
    if count == 1:
        return ["number_plate"]
    return [f"class_{i}" for i in range(count)]


def write_list(path: Path, images: list[Path]) -> None:
    lines = [image.as_posix() for image in images]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Prepare YOLO dataset config.")
    parser.add_argument("--dataset-dir", default=str(backend_dir / "Data"))
    parser.add_argument("--out-dir", default=str(backend_dir / "datasets" / "anpr"))
    parser.add_argument("--train-split-name", default="train")
    parser.add_argument("--test-split-name", default="test")
    parser.add_argument("--val-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--max-per-split",
        type=int,
        default=0,
        help="Limit images per output split (0 = all). Useful for CPU experiments.",
    )
    parser.add_argument(
        "--no-existing-val",
        action="store_true",
        help="Ignore any existing 'valid' folder and carve validation from train.",
    )
    args = parser.parse_args()

    dataset_dir = Path(args.dataset_dir).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()

    train_dir = dataset_dir / args.train_split_name
    test_dir = dataset_dir / args.test_split_name

    # Prefer an existing validation folder if the dataset provides one.
    valid_dir = None
    if not args.no_existing_val:
        for candidate_name in ("valid", "val", "validation"):
            candidate = dataset_dir / candidate_name
            if has_images_folder(candidate):
                valid_dir = candidate
                break

    if not has_images_folder(train_dir):
        print(f"ERROR: No images folder at {train_dir}")
        raise SystemExit(1)

    print(f"Dataset root : {dataset_dir}")
    print(f"Output dir   : {out_dir}")
    print("Validating labels (original dataset is not modified)...")

    train_pool, train_stats = collect_split(train_dir)
    print(f"  train split: {train_stats}")

    test_images: list[Path] = []
    if has_images_folder(test_dir):
        test_images, test_stats = collect_split(test_dir)
        print(f"  test split : {test_stats}")
    else:
        print("  test split : not found (test list will be empty)")

    if not train_pool:
        print("ERROR: No usable training images found.")
        raise SystemExit(1)

    # Reject overlaps between train and test to avoid data leakage.
    test_set = {p.resolve() for p in test_images}
    train_pool = [p for p in train_pool if p.resolve() not in test_set]

    if valid_dir is not None:
        # Use the dataset's own validation split (no leakage with train/test).
        val_images, val_stats = collect_split(valid_dir)
        print(f"  valid split: {val_stats} (using existing folder)")
        val_images = [p for p in val_images if p.resolve() not in test_set]
        val_set = {p.resolve() for p in val_images}
        train_images = [p for p in train_pool if p.resolve() not in val_set]
        if not val_images:
            print("  warning: existing valid split empty, carving from train")
            valid_dir = None

    if valid_dir is None:
        # Deterministic, disjoint train/validation split from the train folder.
        rng = random.Random(args.seed)
        shuffled = train_pool[:]
        rng.shuffle(shuffled)
        val_count = (
            max(1, int(len(shuffled) * args.val_ratio)) if len(shuffled) > 1 else 0
        )
        val_images = shuffled[:val_count]
        train_images = shuffled[val_count:]

    if args.max_per_split > 0:
        train_images = train_images[: args.max_per_split]
        val_images = val_images[: max(1, args.max_per_split // 10)]
        test_images = test_images[: args.max_per_split]

    # Final safety check: no overlap between train and val/test.
    train_set = {p.resolve() for p in train_images}
    val_set = {p.resolve() for p in val_images}
    assert not (train_set & val_set), "Data leakage detected between train and val!"
    assert not (train_set & test_set), "Data leakage detected between train and test!"
    assert not (val_set & test_set), "Data leakage detected between val and test!"

    out_dir.mkdir(parents=True, exist_ok=True)
    write_list(out_dir / "train.txt", train_images)
    write_list(out_dir / "val.txt", val_images)
    write_list(out_dir / "test.txt", test_images)

    class_names = detect_classes(
        [d for d in [train_dir, test_dir, valid_dir] if d is not None]
    )
    names_block = "\n".join(
        f"  {index}: '{name}'" for index, name in enumerate(class_names)
    )
    data_yaml = (
        f"# Auto-generated by scripts/prepare_dataset.py\n"
        f"path: {out_dir.as_posix()}\n"
        f"train: train.txt\n"
        f"val: val.txt\n"
        f"test: test.txt\n"
        f"nc: {len(class_names)}\n"
        f"names:\n{names_block}\n"
    )
    (out_dir / "data.yaml").write_text(data_yaml, encoding="utf-8")

    print("-" * 60)
    print("Prepared splits (no leakage):")
    print(f"  train: {len(train_images)} images")
    print(f"  val  : {len(val_images)} images")
    print(f"  test : {len(test_images)} images")
    print(f"  classes: {class_names}")
    print(f"  data.yaml: {out_dir / 'data.yaml'}")
    print("-" * 60)
    print("Next step: python scripts/train.py --epochs 30 --batch 8 --imgsz 640")


if __name__ == "__main__":
    main()
