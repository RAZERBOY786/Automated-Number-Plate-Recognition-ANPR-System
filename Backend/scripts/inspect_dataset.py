"""Inspect an existing ANPR dataset without modifying it.

Usage (run from the Backend folder):
    python scripts/inspect_dataset.py
    python scripts/inspect_dataset.py --dataset-dir "C:\\path\\to\\Data"
    python scripts/inspect_dataset.py --skip-corrupt-check

The script auto-detects YOLO / Pascal VOC / COCO annotation layouts and prints
a factual report. It never writes to, moves or deletes dataset files.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def find_split_dirs(dataset_dir: Path) -> dict[str, Path]:
    """Find split folders like train/valid/test that contain an images dir."""
    splits: dict[str, Path] = {}
    for child in sorted(dataset_dir.iterdir()):
        if not child.is_dir():
            continue
        if (child / "images").is_dir() or (child / "labels").is_dir():
            splits[child.name] = child
    return splits


def count_images_and_labels(split_dir: Path) -> dict:
    images_dir = split_dir / "images"
    labels_dir = split_dir / "labels"

    images = (
        sorted(p for p in images_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS)
        if images_dir.is_dir()
        else []
    )
    label_files = sorted(labels_dir.glob("*.txt")) if labels_dir.is_dir() else []

    image_stems = {p.stem for p in images}
    label_stems = {p.stem for p in label_files}

    missing_labels = sorted(image_stems - label_stems)
    orphan_labels = sorted(label_stems - image_stems)

    return {
        "images": images,
        "label_files": label_files,
        "missing_labels": missing_labels,
        "orphan_labels": orphan_labels,
    }


def check_corrupted(images: list[Path], limit: int = 0) -> list[str]:
    """Verify images with Pillow. ``limit=0`` checks all images."""
    from PIL import Image, UnidentifiedImageError

    corrupted: list[str] = []
    targets = images if limit <= 0 else images[:limit]
    for path in targets:
        try:
            with Image.open(path) as img:
                img.verify()
        except (UnidentifiedImageError, OSError, ValueError):
            corrupted.append(path.name)
    return corrupted


def analyse_yolo_labels(label_files: list[Path]) -> dict:
    class_counts: Counter = Counter()
    empty = 0
    malformed = 0
    invalid_coords = 0
    total_boxes = 0

    for label in label_files:
        lines = [ln.strip() for ln in label.read_text(encoding="utf-8", errors="ignore").splitlines()]
        lines = [ln for ln in lines if ln]
        if not lines:
            empty += 1
            continue
        for line in lines:
            parts = line.split()
            if len(parts) != 5:
                malformed += 1
                continue
            try:
                class_id = int(float(parts[0]))
                x, y, w, h = (float(v) for v in parts[1:])
            except ValueError:
                malformed += 1
                continue
            class_counts[class_id] += 1
            total_boxes += 1
            if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                invalid_coords += 1
            elif w <= 0.0 or h <= 0.0 or w > 1.0 or h > 1.0:
                invalid_coords += 1

    return {
        "class_counts": class_counts,
        "empty_labels": empty,
        "malformed_lines": malformed,
        "invalid_coordinates": invalid_coords,
        "total_boxes": total_boxes,
    }


def try_load_class_names(dataset_dir: Path) -> Optional[list[str]]:
    """Look for class names in data.yaml or classes.txt."""
    candidates = [
        dataset_dir / "data.yaml",
        dataset_dir / "data.yml",
        dataset_dir / "classes.txt",
    ]
    for candidate in candidates:
        if not candidate.exists():
            continue
        text = candidate.read_text(encoding="utf-8", errors="ignore")
        if candidate.suffix in {".yaml", ".yml"}:
            try:
                import yaml  # type: ignore

                data = yaml.safe_load(text) or {}
                names = data.get("names")
                if isinstance(names, dict):
                    return [str(names[k]) for k in sorted(names)]
                if isinstance(names, list):
                    return [str(n) for n in names]
            except Exception:
                continue
        else:
            names = [ln.strip() for ln in text.splitlines() if ln.strip()]
            if names:
                return names
    return None


def detect_format(dataset_dir: Path, splits: dict[str, Path]) -> str:
    has_yolo = any((split / "labels").is_dir() for split in splits.values())
    has_xml = any(dataset_dir.rglob("*.xml"))
    has_json = any(dataset_dir.rglob("*.json"))
    if has_yolo:
        return "YOLO (txt: class x_center y_center width height)"
    if has_xml:
        return "Pascal VOC XML"
    if has_json:
        return "COCO JSON (or custom JSON)"
    return "Unknown / no annotations found"


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect an ANPR dataset.")
    default_dataset = Path(__file__).resolve().parents[1] / "Data"
    parser.add_argument("--dataset-dir", default=str(default_dataset))
    parser.add_argument(
        "--skip-corrupt-check",
        action="store_true",
        help="Skip Pillow verification (faster on very large datasets)",
    )
    parser.add_argument(
        "--max-corrupt-check",
        type=int,
        default=0,
        help="Only check the first N images for corruption (0 = all)",
    )
    args = parser.parse_args()

    dataset_dir = Path(args.dataset_dir).expanduser().resolve()
    if not dataset_dir.exists():
        print(f"ERROR: Dataset directory not found: {dataset_dir}")
        raise SystemExit(1)

    splits = find_split_dirs(dataset_dir)

    print("=" * 60)
    print("ANPR DATASET REPORT")
    print("=" * 60)
    print(f"Dataset Location : {dataset_dir}")
    print(f"Generated At     : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Annotation Format: {detect_format(dataset_dir, splits)}")

    if not splits:
        # Fallback: maybe images are directly in the dataset root.
        images_dir = dataset_dir / "images"
        if images_dir.is_dir():
            splits = {"root": dataset_dir}
        else:
            print("\nNo split folders (train/valid/test) with images were found.")
            print("Expected folders such as: <split>/images and <split>/labels")
            return

    grand_images = 0
    grand_labels = 0
    grand_boxes = 0
    grand_missing = 0
    grand_empty = 0
    grand_malformed = 0
    grand_invalid_coords = 0
    grand_corrupted = 0
    all_extensions: Counter = Counter()
    all_classes: Counter = Counter()

    for split_name, split_dir in splits.items():
        info = count_images_and_labels(split_dir)
        images = info["images"]
        labels = info["label_files"]
        grand_images += len(images)
        grand_labels += len(labels)
        grand_missing += len(info["missing_labels"])

        all_extensions.update(p.suffix.lower() for p in images)

        corrupted = []
        if not args.skip_corrupt_check:
            corrupted = check_corrupted(images, args.max_corrupt_check)
        grand_corrupted += len(corrupted)

        yolo_stats = analyse_yolo_labels(labels) if labels else None
        if yolo_stats:
            grand_boxes += yolo_stats["total_boxes"]
            grand_empty += yolo_stats["empty_labels"]
            grand_malformed += yolo_stats["malformed_lines"]
            grand_invalid_coords += yolo_stats["invalid_coordinates"]
            all_classes.update(yolo_stats["class_counts"])

        print("-" * 60)
        print(f"SPLIT: {split_name}")
        print(f"  Images          : {len(images)}")
        print(f"  Label files     : {len(labels)}")
        print(f"  Missing labels  : {len(info['missing_labels'])}")
        print(f"  Orphan labels   : {len(info['orphan_labels'])}")
        if yolo_stats:
            print(f"  Total boxes     : {yolo_stats['total_boxes']}")
            print(f"  Empty labels    : {yolo_stats['empty_labels']}")
            print(f"  Malformed lines : {yolo_stats['malformed_lines']}")
            print(f"  Invalid coords  : {yolo_stats['invalid_coordinates']}")
        if not args.skip_corrupt_check:
            print(f"  Corrupted images: {len(corrupted)}")
        if info["missing_labels"]:
            preview = ", ".join(info["missing_labels"][:3])
            print(f"    e.g. missing   : {preview}")

    if args.skip_corrupt_check:
        print("-" * 60)
        print("Corruption check: SKIPPED (use without --skip-corrupt-check)")

    class_names = try_load_class_names(dataset_dir)
    class_ids = sorted(all_classes)
    if class_names:
        resolved = {
            cid: (class_names[cid] if cid < len(class_names) else f"class_{cid}")
            for cid in class_ids
        }
    else:
        resolved = {cid: f"class_{cid}" for cid in class_ids}

    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total Images     : {grand_images}")
    print(f"Total Labels     : {grand_labels}")
    print(f"Total Boxes      : {grand_boxes}")
    print(f"Image Formats    : {dict(all_extensions)}")
    print(f"Number of Classes: {len(class_ids)}")
    print(f"Class Names      : {resolved}")
    print(f"Class Box Counts : {dict(sorted(all_classes.items()))}")
    print(f"Missing Labels   : {grand_missing}")
    print(f"Empty Labels     : {grand_empty}")
    print(f"Malformed Lines  : {grand_malformed}")
    print(f"Invalid Boxes    : {grand_invalid_coords}")
    if not args.skip_corrupt_check:
        print(f"Corrupted Images : {grand_corrupted}")

    print("-" * 60)
    if grand_images == 0:
        print("RESULT: No images found. Check the dataset path/structure.")
    elif grand_labels == 0:
        print(
            "RESULT: Images exist but no bounding-box labels were found.\n"
            "        This dataset is NOT ready for supervised YOLO training.\n"
            "        You must annotate the plates (e.g. with LabelImg/Roboflow) "
            "to create YOLO label files."
        )
    else:
        print(
            "RESULT: Dataset appears ready for YOLO training. Next step:\n"
            "        python scripts/prepare_dataset.py"
        )
    print("=" * 60)


if __name__ == "__main__":
    main()
