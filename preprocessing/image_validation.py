from pathlib import Path
import cv2

ALLOWED = {".jpg", ".jpeg", ".png", ".bmp"}


def validate_image_file(filename: str, file_size: int, max_bytes: int):
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED:
        return False, f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED))}"
    if file_size <= 0:
        return False, "Empty file."
    if file_size > max_bytes:
        return False, f"File too large ({file_size / (1024*1024):.2f} MB). Max is {max_bytes / (1024*1024):.0f} MB."
    return True, "OK"


def get_image_info(path: str):
    img = cv2.imread(path)
    if img is None:
        return None
    h, w = img.shape[:2]
    return {"width": w, "height": h, "channels": img.shape[2] if len(img.shape) == 3 else 1}
