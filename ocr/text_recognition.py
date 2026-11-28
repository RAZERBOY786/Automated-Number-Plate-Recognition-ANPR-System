from typing import Dict, Any
import cv2

_reader_cache = {}


def _get_easyocr_reader(langs):
    key = tuple(langs)
    if key in _reader_cache:
        return _reader_cache[key]
    import easyocr  # lazy import
    reader = easyocr.Reader(list(langs), gpu=False)
    _reader_cache[key] = reader
    return reader


class OCRRecognizer:
    def __init__(self, engine="easyocr", langs=None):
        self.engine = (engine or "easyocr").lower()
        self.langs = langs or ["en"]
        self.error = None

    def recognize(self, plate_bgr) -> Dict[str, Any]:
        if plate_bgr is None or plate_bgr.size == 0:
            return {"text": "", "confidence": 0.0, "raw": [], "error": "Empty plate image"}
        if self.engine == "easyocr":
            return self._easyocr(plate_bgr)
        if self.engine == "paddleocr":
            return self._paddleocr(plate_bgr)
        if self.engine == "tesseract":
            return self._tesseract(plate_bgr)
        return {"text": "", "confidence": 0.0, "raw": [], "error": f"Unsupported OCR engine: {self.engine}"}

    def _easyocr(self, image_bgr):
        try:
            reader = _get_easyocr_reader(self.langs)
            # EasyOCR expects RGB or grayscale
            rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB) if len(image_bgr.shape) == 3 else image_bgr
            results = reader.readtext(rgb, detail=1, paragraph=False)
            if not results:
                return {"text": "", "confidence": 0.0, "raw": [], "error": None}
            # Combine all detections; for plates usually one line, but be robust.
            texts = []
            confs = []
            raw = []
            for bbox, text, conf in results:
                texts.append(text)
                confs.append(float(conf))
                raw.append({"bbox": bbox, "text": text, "confidence": float(conf)})
            combined = "".join(texts)
            avg_conf = sum(confs) / len(confs) if confs else 0.0
            return {"text": combined, "confidence": avg_conf, "raw": raw, "error": None}
        except Exception as e:
            return {"text": "", "confidence": 0.0, "raw": [], "error": str(e)}

    def _paddleocr(self, image_bgr):
        try:
            from paddleocr import PaddleOCR  # lazy
            ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            result = ocr.ocr(image_bgr, cls=True)
            texts, confs, raw = [], [], []
            for line in result or []:
                for item in line or []:
                    bbox, (text, conf) = item
                    texts.append(text)
                    confs.append(float(conf))
                    raw.append({"bbox": bbox, "text": text, "confidence": float(conf)})
            return {"text": "".join(texts), "confidence": (sum(confs) / len(confs) if confs else 0.0), "raw": raw, "error": None}
        except Exception as e:
            return {"text": "", "confidence": 0.0, "raw": [], "error": str(e)}

    def _tesseract(self, image_bgr):
        try:
            import pytesseract
            gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY) if len(image_bgr.shape) == 3 else image_bgr
            config = "--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            text = pytesseract.image_to_string(gray, config=config)
            return {"text": text.strip(), "confidence": 0.0, "raw": [], "error": None}
        except Exception as e:
            return {"text": "", "confidence": 0.0, "raw": [], "error": str(e)}
