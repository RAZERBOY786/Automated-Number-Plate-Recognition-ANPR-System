"""Evaluate OCR predictions against ground truth labels.

CSV format:
  image_path,ground_truth,prediction
or
  ground_truth,prediction

Usage:
  python evaluation/evaluate_ocr.py --csv dataset/test_ocr_labels.csv
"""
import argparse
import csv


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def normalize(s: str) -> str:
    return "".join(ch for ch in (s or "").upper() if ch.isalnum())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    args = parser.parse_args()

    total = 0
    exact = 0
    char_total = 0
    char_correct = 0
    cer_sum = 0.0

    with open(args.csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            gt = normalize(row.get("ground_truth", ""))
            pred = normalize(row.get("prediction", ""))
            if not gt:
                continue
            total += 1
            if gt == pred:
                exact += 1
            dist = levenshtein(gt, pred)
            cer_sum += dist / max(len(gt), 1)
            # char accuracy approximation: 1 - CER, clipped
            char_total += len(gt)
            char_correct += max(len(gt) - dist, 0)

    if total == 0:
        print("No valid rows found.")
        return

    print(f"Samples: {total}")
    print(f"Exact-match accuracy: {exact / total:.4f}")
    print(f"Character accuracy (approx): {char_correct / char_total:.4f}")
    print(f"Character Error Rate (CER): {cer_sum / total:.4f}")


if __name__ == "__main__":
    main()
